"""CAN SLIM + earnings gap-up sleeve in the idle slots (user OK, 2026-11-17).

CAN SLIM is only ~44% invested on average (2016-22): it rarely finds 10 stocks. The earnings gap-up (an 8% stop and a
25% trail, stocks not yet on the CAN SLIM list) made 24.6%/yr on its own (experiments/wider_stop.py). Here one
portfolio of 10 equal slots runs both:
  CAN SLIM part   exactly the live rules: weekly ranking, keep while rank <= 30, no stop, no new buys unless the market
                  is in an uptrend, max 3 per industry, next-open fills, 0.3% per side, idle cash 6%/yr
  gap-up part     daily: earnings gap-up signals (open +3%, close +7%, volume >= 3x on the result day or the next) fill
                  slots CAN SLIM leaves free, highest RS first; 8% stop on closes, 25% trail from the peak once in
                  profit; no re-buy for 10 sessions; no market filter (as tested)
  graduation      a gap-up holding that passes the CAN SLIM rules on a weekly scan becomes a CAN SLIM holding
Variants: C0 CAN SLIM only (must reproduce the live backtest - sanity check); C1 gap-ups give up their slot when
CAN SLIM needs it (weakest gain sold first); C2 CAN SLIM waits for a free slot.
Decision bar (fixed before running): the standard harness bar against the live system (Sharpe +0.03 in both halves of
2016-22, worst drop no more than 3 points deeper, large-cap Sharpe not lower). The gap-up was picked after the
early-signal tournament, so even a pass is provisional until the live record (daily report list) confirms it.
"""
import numpy as np
import pandas as pd

from canslim import portfolio as pf
from canslim import tune
from canslim.exp import STANDARD, Experiment, Outcome, md_table
from canslim.experiments import early_signals as es
from canslim.experiments import vcp

N, COST, CASH, MAXG, KEEP, COOL, STOP, TRAIL = 10, .003, .06, 3, 30, 10, .08, .25


def simulate(lab, score, ep, start, end, mode="none"):
    """mode: none (CAN SLIM only) | bump (gap-ups yield their slot) | wait (CAN SLIM waits)."""
    C, O = lab.P["close"], lab.P["open"]
    days = C.loc[start:end].index
    cols = {s: i for i, s in enumerate(C.columns)}
    cv, ov = C.reindex(days).values, O.reindex(days).values
    epv = ep.reindex(index=days, columns=C.columns).fillna(False).values if mode != "none" else None
    rsv = vcp.daily(lab.S["rs_ibd"], C).reindex(days).values
    ms = lab.ms.reindex(days).values
    rebal = set(score.index)
    ind = lab.ind
    cash, pos, eq, expo, trades = 1.0, {}, [], [], []
    psell, pbuy, last_exit = {}, [], {}
    drf = (1 + CASH) ** (1 / 252) - 1
    for k, d in enumerate(days):
        for s in list(psell):                                   # 1) fills at the open
            p = ov[k, cols[s]]
            if np.isnan(p):
                continue
            h = pos.pop(s)
            cash += h["sh"] * p * (1 - COST)
            trades.append({"sym": s, "tag": h["tag"], "entry_date": h["since"], "exit_date": d,
                           "ret": p / h["entry"] * (1 - COST) ** 2 - 1, "why": psell.pop(s)})
            last_exit[s] = k
        if pbuy:
            port = cash + sum(h["sh"] * np.nan_to_num(cv[k - 1, cols[s]]) for s, h in pos.items())
            slot = port / N
            for s, tag in pbuy:
                p = ov[k, cols[s]]
                if np.isnan(p) or s in pos or len(pos) >= N or cash < slot * .5:
                    continue
                spend = min(slot, cash)
                pos[s] = {"sh": spend * (1 - COST) / p, "entry": p, "since": d, "tag": tag, "peak": p, "last": p}
                cash -= spend
            pbuy = []
        cash *= 1 + drf                                          # 2) mark at the close
        val = 0.0
        for s, h in pos.items():
            px = cv[k, cols[s]]
            if not np.isnan(px):
                h["last"] = px
                h["peak"] = max(h["peak"], px)
            val += h["sh"] * h["last"]
        eq.append(cash + val)
        expo.append(val / (cash + val))
        for s, h in pos.items():                                 # 3) gap-up exits
            if h["tag"] == "ep" and s not in psell:
                if h["last"] <= h["entry"] * (1 - STOP):
                    psell[s] = "ep stop"
                elif h["peak"] > h["entry"] and h["last"] <= h["peak"] * (1 - TRAIL):
                    psell[s] = "ep trail"
        bad = ms[k] not in ("CONFIRMED_UPTREND", "UPTREND_UNDER_PRESSURE")
        if d in rebal:                                           # 4) weekly CAN SLIM decisions (live rules)
            row = score.loc[d].dropna().sort_values(ascending=False)
            rank = pd.Series(np.arange(1, len(row) + 1), index=row.index)
            for s, h in pos.items():
                if h["tag"] == "ep" and s not in psell and s in rank.index:
                    h["tag"] = "cs"                              # graduation
                if h["tag"] == "cs" and s not in psell and rank.get(s, 10 ** 9) > KEEP:
                    psell[s] = "rank"
            if not bad:
                keep = [s for s in pos if s not in psell]
                groups = pd.Series([ind.get(s) for s in keep]).value_counts().to_dict()
                free = N - len(keep)
                want = []
                for s in row.index:
                    if s in pos:
                        continue
                    g = ind.get(s)
                    if g and groups.get(g, 0) >= MAXG:
                        continue
                    want.append(s)
                    groups[g] = groups.get(g, 0) + 1
                    if len(want) >= N:
                        break
                if mode == "bump" and len(want) > free:
                    eps = sorted([s for s in keep if pos[s]["tag"] == "ep"], key=lambda s: pos[s]["last"] / pos[s]["entry"])
                    for s in eps[:len(want) - free]:
                        psell[s] = "bumped"
                        free += 1
                pbuy += [(s, "cs") for s in want[:max(free, 0)]]
        if epv is not None:                                      # 5) daily gap-up buys into what is still free
            held = [s for s in pos if s not in psell]
            free = N - len(held) - len(pbuy)
            if free > 0:
                cand = [C.columns[j] for j in np.flatnonzero(epv[k])]
                cand = [s for s in cand if s not in pos and k - last_exit.get(s, -999) > COOL
                        and s not in {x for x, _ in pbuy}]
                cand.sort(key=lambda s: -np.nan_to_num(rsv[k, cols[s]], nan=-9))
                groups = pd.Series([ind.get(s) for s in held] + [ind.get(s) for s, _ in pbuy]).value_counts().to_dict()
                for s in cand:
                    if free <= 0:
                        break
                    g = ind.get(s)
                    if g and groups.get(g, 0) >= MAXG:
                        continue
                    pbuy.append((s, "ep"))
                    groups[g] = groups.get(g, 0) + 1
                    free -= 1
    e = pd.Series(eq, index=days)
    T = pd.DataFrame(trades)
    st = pf.stats(e, T, pd.Series(expo, index=days))
    if len(T):
        for tag in ("cs", "ep"):
            t = T[T.tag == tag]
            st[f"{tag} trades/yr"] = round(len(t) / (len(days) / 252), 0)
            st[f"{tag} avg %"] = round(t.ret.mean() * 100, 1) if len(t) else None
        st["bumped/yr"] = round((T.why == "bumped").sum() / (len(days) / 252), 1)
    return e, T, st


def run(ctx) -> Outcome:
    lab = ctx.lab
    sig, _ = es.signals(ctx)
    ep = sig["EP earnings gap-up"]
    big_d = vcp.daily(lab.big.astype(float), lab.P["close"]).fillna(0).astype(bool)
    rows = []
    variants = {"C0 CAN SLIM only (sanity: = live)": "none", "C1 + gap-ups, yield slot to CAN SLIM": "bump",
                "C2 + gap-ups, CAN SLIM waits": "wait"}
    for pname, (a, b) in {"2016-22": tune.TUNE, "2023+": tune.HOLD}.items():
        live = ctx.run(period=(a, b))
        r = {"period": pname, "variant": "live backtest", **{k: live.stats.get(k) for k in ("CAGR %", "Sharpe", "maxDD %", "invested %")}}
        rows.append(r)
        print(f"  {pname:<8} {'live backtest':<40} CAGR {r['CAGR %']:>5}  Sharpe {r['Sharpe']:>5}  maxDD {r['maxDD %']:>6}", flush=True)
        for name, mode in variants.items():
            e, T, st = simulate(lab, ctx.score, ep, a, b, mode)
            eb, _, _ = simulate(lab, ctx.score.where(lab.big), ep & big_d, a, b, mode)
            r = {"period": pname, "variant": name, **{k: st.get(k) for k in
                 ("CAGR %", "Sharpe", "maxDD %", "invested %", "cs trades/yr", "cs avg %", "ep trades/yr", "ep avg %", "bumped/yr")},
                 "big Sharpe": pf.stats(eb)["Sharpe"]}
            if pname == "2016-22":
                for hn, (x, y) in tune.HALVES.items():
                    s_ = pf.stats(e.loc[x:y])
                    r[f"Sharpe {hn}"], r[f"CAGR {hn}"] = s_["Sharpe"], s_["CAGR %"]
            rows.append(r)
            print(f"  {pname:<8} {name:<40} CAGR {r['CAGR %']:>5}  Sharpe {r['Sharpe']:>5}  maxDD {r['maxDD %']:>6}  "
                  f"invested {r['invested %']}  ep/yr {r.get('ep trades/yr')}  ep avg {r.get('ep avg %')}", flush=True)
    t = pd.DataFrame(rows)
    T = t[t.period == "2016-22"].set_index("variant")
    base = T.loc["C0 CAN SLIM only (sanity: = live)"]
    live = T.loc["live backtest"]
    sane = abs(base["CAGR %"] - live["CAGR %"]) <= 1.0
    passed = [v for v in ("C1 + gap-ups, yield slot to CAN SLIM", "C2 + gap-ups, CAN SLIM waits") if STANDARD.test(T.loc[v], base)]
    t["passes bar"] = [r.period == "2016-22" and r.variant in passed for r in t.itertuples()]
    decision = ((", ".join(passed) + " pass the bar (provisional: live record first)") if passed else
                "no combined version passes the bar")
    if not sane:
        decision = f"SANITY CHECK FAILED (C0 {base['CAGR %']}% vs live {live['CAGR %']}%) - results not usable; " + decision
    H = t[t.period == "2023+"].set_index("variant")
    takeaway = (f"2016-22: CAN SLIM alone {base['CAGR %']}%/yr, Sharpe {base['Sharpe']}, worst drop {base['maxDD %']}%, "
                f"invested {base['invested %']}%; with gap-ups in the idle slots "
                + "; ".join(f"{v.split(' ', 1)[0]} {T.at[v, 'CAGR %']}% / {T.at[v, 'Sharpe']} / {T.at[v, 'maxDD %']}%, invested "
                            f"{T.at[v, 'invested %']}% (2023+ {H.at[v, 'CAGR %']}% / {H.at[v, 'maxDD %']}%)"
                            for v in ("C1 + gap-ups, yield slot to CAN SLIM", "C2 + gap-ups, CAN SLIM waits"))
                + f". Live 2023+: {H.at['live backtest', 'CAGR %']}%. {decision}.")
    return Outcome(t, decision, takeaway, md_table(t), "Passed the bar - needs a decision" if passed and sane
                   else "Tested, not adopted", tested=2)


EXPERIMENT = Experiment(
    slug="combo-ep", title="CAN SLIM + earnings gap-ups in the idle slots",
    question="CAN SLIM sits in cash more than half the time. Does filling the free slots with earnings gap-up stocks "
             "(8% stop, 25% trail, graduating to CAN SLIM when they qualify) improve the whole portfolio?",
    tags="cash drag, earnings gap-up, episodic pivot, combined portfolio, CAN SLIM", bar=None, run=run,
    method=__doc__.split("Here one", 1)[1].split("Decision bar")[0].strip())
