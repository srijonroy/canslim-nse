"""Robustness of CAN SLIM + earnings gap-ups (experiments/combo_ep.py, C1 passed the bar on 2026-11-17).

The gap-up was chosen after seeing the early-signal tournament, so a pass could be a lucky fit. If the edge is real,
nearby settings should give similar results and harsher fills should not erase it. Variants of C1 (gap-ups yield their
slot to CAN SLIM):
  thresholds   close +5% / +10% (instead of +7%); volume 2x / 4x (instead of 3x)
  fills        skip a gap-up buy when the next day opens at its high after a >= 4.9% gap (likely locked at the upper
               circuit); and buy at the next day's CLOSE instead of the open (paying up)
No decision bar: this is a check of the C1 result, not a new idea. "Holds" = every variant keeps Sharpe above the
live system's in both halves of 2016-22.
"""
import numpy as np
import pandas as pd

from canslim import portfolio as pf
from canslim import tune
from canslim.exp import Experiment, Outcome, md_table
from canslim.experiments import combo_ep as ce
from canslim.experiments import early_signals as es
from canslim.experiments import vcp


def ep_mask(ctx, close_up=1.07, vol_x=3.0):
    lab = ctx.lab
    P = lab.P
    o, c, v = P["open"], P["close"], P["volume"]
    liquid = vcp.daily(lab.U.astype(float), c).fillna(0).astype(bool)
    v50 = v.rolling(50, min_periods=40).mean().shift(1)
    pc = c.shift(1)
    big = (o >= 1.03 * pc) & (c >= close_up * pc) & (v >= vol_x * v50)
    win = pd.DataFrame(False, index=c.index, columns=c.columns)
    for sym, f in lab.fund.items():
        if sym in win.columns:
            pos = c.index.searchsorted(pd.to_datetime(f["q"]["known"]).dropna().values)
            j = win.columns.get_loc(sym)
            for p in pos:
                for q in (p, p + 1):
                    if q < len(c.index):
                        win.iat[q, j] = True
    on_list = vcp.daily(ctx.score.notna().astype(float), c).fillna(0).astype(bool)
    return big & win & liquid & ~on_list


def run(ctx) -> Outcome:
    lab = ctx.lab
    P = lab.P
    base = ep_mask(ctx)
    o, h, c = P["open"], P["high"], P["close"]
    locked_next = ((o >= h) & (o >= 1.049 * c.shift(1))).shift(-1, fill_value=False)   # next day opens locked
    variants = {
        "C1 as tested (close +7%, volume 3x)": (base, "open"),
        "close +5%": (ep_mask(ctx, close_up=1.05), "open"),
        "close +10%": (ep_mask(ctx, close_up=1.10), "open"),
        "volume 2x": (ep_mask(ctx, vol_x=2.0), "open"),
        "volume 4x": (ep_mask(ctx, vol_x=4.0), "open"),
        "skip likely upper-circuit opens": (base & ~locked_next, "open"),
        "buy at the next day's close": (base, "close"),
    }
    rows = []
    for pname, (a, b) in {"2016-22": tune.TUNE, "2023+": tune.HOLD}.items():
        e0, _, s0 = ce.simulate(lab, ctx.score, base, a, b, "none")
        r = {"period": pname, "variant": "CAN SLIM alone (live)", **{k: s0.get(k) for k in ("CAGR %", "Sharpe", "maxDD %")}}
        if pname == "2016-22":
            for hn, (x, y) in tune.HALVES.items():
                r[f"Sharpe {hn}"] = pf.stats(e0.loc[x:y])["Sharpe"]
        rows.append(r)
        for name, (m, fill) in variants.items():
            if fill == "close":                   # buying at the next close = shift the opens to the closes for gap-up buys
                P2 = dict(P, open=P["open"].where(~m.shift(1, fill_value=False), P["close"]))
                lab2 = type("L", (), {})()
                lab2.__dict__.update(lab.__dict__)
                lab2.P = P2
                e, T, st = ce.simulate(lab2, ctx.score, m, a, b, "bump")
            else:
                e, T, st = ce.simulate(lab, ctx.score, m, a, b, "bump")
            r = {"period": pname, "variant": name, **{k: st.get(k) for k in
                 ("CAGR %", "Sharpe", "maxDD %", "invested %", "ep trades/yr", "ep avg %")}}
            if pname == "2016-22":
                for hn, (x, y) in tune.HALVES.items():
                    r[f"Sharpe {hn}"] = pf.stats(e.loc[x:y])["Sharpe"]
            rows.append(r)
            print(f"  {pname:<8} {name:<38} CAGR {r['CAGR %']:>5}  Sharpe {r['Sharpe']:>5}  maxDD {r['maxDD %']:>6}  "
                  f"ep/yr {r.get('ep trades/yr')}  ep avg {r.get('ep avg %')}", flush=True)
    t = pd.DataFrame(rows)
    T = t[t.period == "2016-22"].set_index("variant")
    live = T.loc["CAN SLIM alone (live)"]
    hold = [v for v in variants if all(T.at[v, f"Sharpe {hn}"] > live[f"Sharpe {hn}"] for hn in tune.HALVES)]
    ok = len(hold) == len(variants)
    decision = ("holds: every variant beats CAN SLIM alone in both halves" if ok else
                f"fragile: {len(variants) - len(hold)} of {len(variants)} variants do not beat CAN SLIM alone in both halves "
                f"({', '.join(v for v in variants if v not in hold)})")
    rng = T.loc[list(variants)]
    takeaway = (f"2016-22 CAGR across the {len(variants)} variants {rng['CAGR %'].min()}-{rng['CAGR %'].max()}% (CAN SLIM alone "
                f"{live['CAGR %']}%), Sharpe {rng['Sharpe'].min()}-{rng['Sharpe'].max()} ({live['Sharpe']}), worst drop "
                f"{rng['maxDD %'].min()} to {rng['maxDD %'].max()}% ({live['maxDD %']}%). Result {decision}.")
    return Outcome(t, decision, takeaway, md_table(t), "Robustness check", tested=0)


EXPERIMENT = Experiment(
    slug="combo-ep-robust", title="Robustness: CAN SLIM + earnings gap-ups under other settings and harsher fills",
    question="Does the CAN SLIM + gap-up result survive nearby thresholds, likely upper-circuit opens and paying the "
             "next day's close?", tags="robustness, earnings gap-up, circuit limits, combined portfolio", bar=None, run=run,
    method=__doc__.split("Variants of C1", 1)[1].split("No decision bar")[0].strip())
