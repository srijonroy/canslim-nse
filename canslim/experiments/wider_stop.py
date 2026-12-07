"""Wider stop: 10-11% instead of 8% (user, 2026-11-17).

In the standalone tests most trades ended at the 8% stop (60-90%), many presumably on ordinary noise. Same strategies,
same simulator (experiments/ma200_touch.simulate: 10 slots, next open, 0.3% per side, stop on closes, 25% trail from
the peak once in profit), stop 8% vs 10% vs 11%:
  200-day pullback, market uptrend only   (best version of experiments/ma200_touch.py)
  VCP breakouts                           (experiments/vcp.py)
  Earnings gap-up                         (experiments/early_signals.py, stocks not yet on the CAN SLIM list)
And the live CAN SLIM system (no stop today) with a 10% / 11% stop.
Decision bars (fixed before running, 2016-22): standalone - Sharpe above Nifty 500 in both halves; CAN SLIM - the
standard harness bar against the live system.
"""
import pandas as pd

from canslim import portfolio as pf
from canslim import tune
from canslim.exp import STANDARD, Experiment, Outcome, md_table
from canslim.experiments import early_signals as es
from canslim.experiments import ma200_touch as mt
from canslim.experiments import vcp

STOPS = (.08, .10, .11)


def run(ctx) -> Outcome:
    lab = ctx.lab
    X = vcp.panels(lab)
    sig_es, _ = es.signals(ctx)
    strategies = {
        "200-day pullback, uptrend only": (mt.signals(lab.P, lab.U, "pullback"), True),
        "VCP breakouts": (X["stage2"] & X["brk"] & X["vcp"], False),
        "Earnings gap-up": (sig_es["EP earnings gap-up"], False),   # as in the tournament: not yet on the CAN SLIM list
    }
    nifty = ctx.index("NIFTY 500")
    rs = lab.S["rs_ibd"]
    rows = []

    def add(name, pname, e, st, extra=None):
        r = {"period": pname, "variant": name, **{k: st.get(k) for k in
             ("CAGR %", "Sharpe", "maxDD %", "invested %", "trades/yr", "win %", "avg win %", "avg loss %", "stopped %")},
             **(extra or {})}
        if pname == "2016-22":
            for hn, (a, b) in tune.HALVES.items():
                s_ = pf.stats(e.loc[a:b])
                r[f"Sharpe {hn}"], r[f"CAGR {hn}"] = s_["Sharpe"], s_["CAGR %"]
        rows.append(r)
        print(f"  {pname:<8} {name:<44} CAGR {r['CAGR %']:>5}  Sharpe {r['Sharpe']:>5}  maxDD {r['maxDD %']:>6}  "
              f"stopped {r.get('stopped %')}  avg loss {r.get('avg loss %')}", flush=True)

    for pname, (a, b) in {"2016-22": tune.TUNE, "2023+": tune.HOLD}.items():
        n = nifty.loc[a:b]
        add("Nifty 500 (index)", pname, n / n.iloc[0], pf.stats(n))
        for sname, (sg, mf) in strategies.items():
            for stop in STOPS:
                e, T, st = mt.simulate(lab.P, sg, rs, lab.ind, a, b, stop, .25, lab.ms if mf else None)
                add(f"{sname}, {stop:.0%} stop", pname, e, st)
        for stop in (None, .10, .11):
            res = ctx.run(cfg=ctx.cfg(stop=stop), period=(a, b))
            big = ctx.run(cfg=ctx.cfg(stop=stop), period=(a, b), big=True).stats["Sharpe"]
            st = {**res.stats, **pf.stats(res.equity, res.trades)}
            if len(res.trades):
                st["stopped %"] = round((res.trades.why == "stop").mean() * 100, 0)
            add("CAN SLIM live (no stop)" if stop is None else f"CAN SLIM, {stop:.0%} stop", pname, res.equity, st,
                {"big Sharpe": big})
    t = pd.DataFrame(rows)
    T = t[t.period == "2016-22"].set_index("variant")
    nb = T.loc["Nifty 500 (index)"]
    stand = [v for v in T.index if not v.startswith(("CAN SLIM", "Nifty"))
             and all(T.at[v, f"Sharpe {h}"] > nb[f"Sharpe {h}"] for h in tune.HALVES)]
    base = T.loc["CAN SLIM live (no stop)"]
    cs = [v for v in ("CAN SLIM, 10% stop", "CAN SLIM, 11% stop") if STANDARD.test(T.loc[v], base)]
    t["passes bar"] = [r.period == "2016-22" and r.variant in stand + cs for r in t.itertuples()]
    decision = ((", ".join(stand) + " beat Nifty 500 in both halves") if stand else
                "no standalone strategy beats Nifty 500 in both halves at any stop") + \
               ("; " + ", ".join(cs) + " pass the CAN SLIM bar" if cs else "; a 10-11% stop does not pass the CAN SLIM bar")

    def trio(s):
        return " / ".join(f"{T.at[f'{s}, {x:.0%} stop', 'CAGR %']}%" for x in STOPS)
    takeaway = ("2016-22 return a year with an 8% / 10% / 11% stop: " + "; ".join(f"{s} {trio(s)}" for s in strategies)
                + f"; CAN SLIM no stop {base['CAGR %']}%, 10% {T.at['CAN SLIM, 10% stop', 'CAGR %']}%, 11% "
                f"{T.at['CAN SLIM, 11% stop', 'CAGR %']}% (Nifty 500 {nb['CAGR %']}%). {decision}.")
    n_tested = len(strategies) * (len(STOPS) - 1) + 2
    return Outcome(t, decision, takeaway, md_table(t), "Passed the bar - needs a decision" if (stand or cs)
                   else "Tested, not adopted", tested=n_tested)


EXPERIMENT = Experiment(
    slug="wider-stop", title="Wider stop: 10-11% instead of 8%",
    question="Most trades in the standalone strategies ended at the 8% stop. Does a 10-11% stop let more of them "
             "work, and does it help CAN SLIM?",
    tags="stop loss, risk, 200-day, VCP, earnings gap-up, CAN SLIM", bar=None, run=run,
    method=__doc__.split("Same strategies", 1)[1].split("Decision bars")[0].strip())
