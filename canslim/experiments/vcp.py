"""Volatility contraction (VCP, Minervini) - do tightening bases in uptrends predict big moves? (user idea, 2026-11-17)

User's observation: big winners show months of volatility contraction before they blast off. Looking only at
winners cannot tell how many contractions led nowhere, so this compares VCP breakouts with every other breakout
in the same uptrending stocks on the same days.

Definitions (fixed before running):
  stage 2   Minervini trend template: close > 50 > 150 > 200-day SMA, 200-day higher than 20 sessions ago, close
            >= 1.3 x 52-week low and >= 0.75 x 52-week high; liquid universe (Rs 3 Cr/day)
  VCP       the last 60 sessions split into three 20-session blocks; range of a block = (highest high - lowest low)
            / highest high. Contraction: range1 > range2 > range3, the last one <= 10%, and range1 >= 1.5 x range3
  dry-up    10-day average volume < 0.8 x the 50-day average (in the last block)
  breakout  first close above the highest high of the previous 20 sessions (the last block = the pivot)
Groups, all stage 2 on the breakout day (pattern measured up to the day before):
  VCP + dry-up breakout | VCP breakout | other breakout (no contraction) | all stage-2 days (base rate)
Outcomes from the next day's open: return after 3/6/12 months minus Nifty 500, % doubling within 12 months,
% hitting -8% before +20% (a stop-loss trader is out).

Part 2, portfolios (same conventions as experiments/ma200_touch.py: 10 slots, next open, 0.3% per side):
  VCP breakouts alone with an 8% stop + 25% trail; the same buying only in a market uptrend;
  CAN SLIM that buys only on a VCP breakout (holdings and sells as the live system).
Decision bars (fixed before running, 2016-22 only, both halves):
  pattern  VCP (+dry-up) breakouts beat other breakouts on median 6-month excess AND on % doubling in both halves
  trading  standalone: Sharpe above Nifty 500 in both halves; CAN SLIM variant: the standard harness bar
"""
import numpy as np
import pandas as pd

from canslim import tune
from canslim.exp import STANDARD, TUNE_OUT, Experiment, Outcome, md_table
from canslim.experiments import ma200_touch as mt
from canslim import portfolio as pf


def daily(df: pd.DataFrame, like: pd.DataFrame) -> pd.DataFrame:
    """The backtest cache stores U / S / score WEEKLY; carry each value forward to the daily price index (no look-ahead:
    a weekly value is known on its own date). Bug found 2026-11-17: plain reindex_like left non-scan days as NaN/False."""
    return df.reindex(like.index.union(df.index)).ffill().reindex(index=like.index, columns=like.columns)


def panels(lab):
    P, U = lab.P, lab.U
    o, h, lo, c, v = P["open"], P["high"], P["low"], P["close"], P["volume"]
    sma = {n: c.rolling(n, min_periods=int(n * .9)).mean() for n in (50, 150, 200)}
    hi52, lo52 = h.rolling(252, min_periods=200).max(), lo.rolling(252, min_periods=200).min()
    stage2 = ((c > sma[50]) & (sma[50] > sma[150]) & (sma[150] > sma[200]) & (sma[200] > sma[200].shift(20))
              & (c >= 1.3 * lo52) & (c >= .75 * hi52) & daily(U.astype(float), c).fillna(0).astype(bool))

    def rng(k):                                   # block k: sessions (k-1)*20+1 .. k*20 before today, up to yesterday
        end = (3 - k) * 20 + 1
        H = h.shift(end).rolling(20, min_periods=18).max()
        L = lo.shift(end).rolling(20, min_periods=18).min()
        return (H - L) / H
    r1, r2, r3 = rng(1), rng(2), rng(3)          # r1 oldest, r3 newest (sessions 1-20 before today)
    vcp = (r1 > r2) & (r2 > r3) & (r3 <= .10) & (r1 >= 1.5 * r3)
    v50 = v.rolling(50, min_periods=40).mean()
    dry = v.shift(1).rolling(10, min_periods=8).mean() < .8 * v50.shift(1)
    pivot = h.shift(1).rolling(20, min_periods=18).max()
    brk = (c > pivot) & ~(c.shift(1) > pivot.shift(1))
    # rng() blocks end at yesterday, so the pattern never uses the breakout day itself
    return dict(stage2=stage2, vcp=vcp, dry=dry, brk=brk, r3=r3)


def outcomes(lab, mask: pd.DataFrame, nifty: pd.Series, a, b, extra: dict | None = None):
    """Per event: excess 63/126/252, doubled within 252, stop-first (-8% before +20%)."""
    O, C = lab.P["open"], lab.P["close"]
    days = C.index
    m = mask.loc[a:b]
    ev = np.argwhere(m.values)
    if not len(ev):
        return pd.DataFrame()
    pos0 = days.get_indexer(m.index)
    Ov, Cv = O.values, C.values
    nv = nifty.reindex(days).ffill().values
    rows = []
    for i, j in ev:
        k = pos0[i] + 1                            # entry at the next open
        if k >= len(days) or not Ov[k, j] == Ov[k, j]:
            continue
        e = Ov[k, j]
        path = Cv[k:k + 253, j]
        r = {"date": days[k], "sym": C.columns[j]}
        for nm, pv in (extra or {}).items():       # value of another panel on the signal day (aligned with C)
            r[nm] = float(pv[pos0[i], j])
        for hz, n in (("3m", 63), ("6m", 126), ("12m", 252)):
            if k + n < len(days) and Cv[k + n, j] == Cv[k + n, j]:
                r[hz] = Cv[k + n, j] / e - 1 - (nv[k + n] / nv[k - 1] - 1)
        full = len(path) >= 252
        r["2x"] = float(np.nanmax(path) >= 2 * e) if full else np.nan
        up, dn = np.flatnonzero(path >= 1.2 * e), np.flatnonzero(path <= .92 * e)
        r["stop first"] = float(len(dn) > 0 and (not len(up) or dn[0] < up[0])) if full else np.nan
        rows.append(r)
    return pd.DataFrame(rows)


def summarize(name, df, half):
    if not len(df):
        return {"group": name, "period": half, "events": 0}
    return {"group": name, "period": half, "events": len(df), "events/yr": round(len(df) / max(df.date.dt.year.nunique(), 1)),
            "median 3m excess %": round(df["3m"].median() * 100, 1), "median 6m excess %": round(df["6m"].median() * 100, 1),
            "median 12m excess %": round(df["12m"].median() * 100, 1), "mean 12m excess %": round(df["12m"].mean() * 100, 1),
            "doubled in 12m %": round(df["2x"].mean() * 100, 1), "-8% before +20% %": round(df["stop first"].mean() * 100, 1)}


def run(ctx) -> Outcome:
    lab = ctx.lab
    X = panels(lab)
    nifty = ctx.index("NIFTY 500")
    s2 = X["stage2"]
    groups = {
        "VCP + dry-up breakout": s2 & X["brk"] & X["vcp"] & X["dry"],
        "VCP breakout": s2 & X["brk"] & X["vcp"],
        "other breakout (no contraction)": s2 & X["brk"] & ~X["vcp"],
    }
    rng = np.random.default_rng(7)                 # base rate: a 3% random sample of stage-2 days (it is huge)
    base = s2 & pd.DataFrame(rng.random(s2.shape) < .03, index=s2.index, columns=s2.columns)
    groups["all stage-2 days (3% sample)"] = base
    halves = {**tune.HALVES, "2023+": ("2023-01-01", None)}
    rows = []
    for name, m in groups.items():
        for hn, (a, b) in halves.items():
            r = summarize(name, outcomes(lab, m, nifty, a, b), hn)
            rows.append(r)
            print(f"  {hn:<6} {name:<34} n {r['events']:>6}  6m {r.get('median 6m excess %')}  "
                  f"2x {r.get('doubled in 12m %')}  stop-first {r.get('-8% before +20% %')}", flush=True)
    E = pd.DataFrame(rows)
    ix = E.set_index(["group", "period"])

    def beats(g):
        return all(ix.at[(g, h), "median 6m excess %"] > ix.at[("other breakout (no contraction)", h), "median 6m excess %"]
                   and ix.at[(g, h), "doubled in 12m %"] > ix.at[("other breakout (no contraction)", h), "doubled in 12m %"]
                   for h in tune.HALVES)
    pattern_pass = [g for g in ("VCP + dry-up breakout", "VCP breakout") if beats(g)]

    # ---- part 2: portfolios
    nb = ctx.index("NIFTY 500")
    sig = groups["VCP breakout"]
    sig_dry = groups["VCP + dry-up breakout"]
    P_rows = []
    periods = {"2016-22": tune.TUNE, "2023+": tune.HOLD}

    def add(name, pname, e, st):
        r = {"period": pname, "variant": name, **{k: st.get(k) for k in
             ("CAGR %", "Sharpe", "maxDD %", "invested %", "trades/yr", "win %", "avg win %", "avg loss %")}}
        if pname == "2016-22":
            for hn, (a, b) in tune.HALVES.items():
                s_ = pf.stats(e.loc[a:b])
                r[f"Sharpe {hn}"], r[f"CAGR {hn}"] = s_["Sharpe"], s_["CAGR %"]
        P_rows.append(r)
        print(f"  {pname:<8} {name:<44} CAGR {r['CAGR %']:>5}  Sharpe {r['Sharpe']:>5}  maxDD {r['maxDD %']:>6}", flush=True)

    rs = lab.S["rs_ibd"]
    for pname, (a, b) in periods.items():
        n = nb.loc[a:b]
        add("Nifty 500 (index)", pname, n / n.iloc[0], pf.stats(n))
        live = ctx.run(period=(a, b))
        add("CAN SLIM live system", pname, live.equity, {**live.stats, **pf.stats(live.equity, live.trades)})
        for name, sg, mf in (("VCP breakouts, 8% stop + 25% trail", sig, False),
                             ("VCP breakouts, uptrend only", sig, True),
                             ("VCP + dry-up breakouts, 8% stop + 25% trail", sig_dry, False)):
            e, T, st = mt.simulate(lab.P, sg, rs, lab.ind, a, b, .08, .25, lab.ms if mf else None)
            add(name, pname, e, st)
        res = ctx.run(period=(a, b), entry_ok=sig)
        add("CAN SLIM, buy only on a VCP breakout", pname, res.equity, {**res.stats, **pf.stats(res.equity, res.trades)})
        bg = ctx.run(period=(a, b), big=True, entry_ok=sig)
        P_rows[-1]["big Sharpe"] = bg.stats["Sharpe"]
    T = pd.DataFrame(P_rows)
    Tt = T[T.period == "2016-22"].set_index("variant")
    nbr = Tt.loc["Nifty 500 (index)"]
    standalone = [v for v in Tt.index if v.startswith("VCP")
                  and all(Tt.at[v, f"Sharpe {h}"] > nbr[f"Sharpe {h}"] for h in tune.HALVES)]
    live_big = ctx.run(period=tune.TUNE, big=True).stats["Sharpe"]
    base_row = {**Tt.loc["CAN SLIM live system"].to_dict(), "big Sharpe": live_big}
    cs_row = Tt.loc["CAN SLIM, buy only on a VCP breakout"].to_dict()
    cs_pass = STANDARD.test(cs_row, base_row)

    out = TUNE_OUT / "vcp"
    out.mkdir(parents=True, exist_ok=True)
    E.to_csv(out / "pattern.csv", index=False)
    T.to_csv(out / "portfolios.csv", index=False)
    g = "VCP breakout"
    o_ = "other breakout (no contraction)"
    decision = (("Pattern: " + (", ".join(pattern_pass) + " beat other breakouts in both halves" if pattern_pass
                                else "VCP breakouts do NOT beat other breakouts in both halves")) + ". Trading: "
                + ((", ".join(standalone) + " beat Nifty 500") if standalone else "no standalone version beats Nifty 500 in both halves")
                + ("; CAN SLIM buying only on VCP breakouts PASSES the bar" if cs_pass else
                   "; CAN SLIM buying only on VCP breakouts does not pass the bar"))
    takeaway = (f"2016-22, VCP breakouts vs other breakouts in the same stage-2 stocks: median 6-month excess "
                f"{ix.at[(g, '16-19'), 'median 6m excess %']}% vs {ix.at[(o_, '16-19'), 'median 6m excess %']}% (2016-19), "
                f"{ix.at[(g, '20-22'), 'median 6m excess %']}% vs {ix.at[(o_, '20-22'), 'median 6m excess %']}% (2020-22); "
                f"doubled within a year {ix.at[(g, '16-19'), 'doubled in 12m %']}% vs {ix.at[(o_, '16-19'), 'doubled in 12m %']}% "
                f"and {ix.at[(g, '20-22'), 'doubled in 12m %']}% vs {ix.at[(o_, '20-22'), 'doubled in 12m %']}%. "
                f"CAN SLIM buying only on VCP breakouts: {cs_row['CAGR %']}%/yr, Sharpe {cs_row['Sharpe']}, worst drop "
                f"{cs_row['maxDD %']}% vs live {base_row['CAGR %']}% / {base_row['Sharpe']} / {base_row['maxDD %']}%. {decision}.")
    body = ("**Part 1 - pattern (events)**\n\n" + md_table(E) + "\n\n**Part 2 - portfolios**\n\n" + md_table(T)
            + "\n\nCaveats: only stocks listed today; the contraction is a mechanical proxy (three 20-session blocks), "
              "not a chart reader's judgement; breakouts are on the close, bought the next open.")
    passed = bool(pattern_pass) and (cs_pass or bool(standalone))
    return Outcome(E, decision, takeaway, body, "Passed the bar - needs a decision" if passed else "Tested, not adopted",
                   tested=5)


EXPERIMENT = Experiment(
    slug="vcp", title="Volatility contraction (VCP): do tightening bases predict big moves?",
    question="Big winners often show months of shrinking price swings before they take off (Minervini's VCP). "
             "Do such breakouts actually do better than other breakouts in uptrending stocks, and can a system "
             "trade them?",
    tags="VCP, volatility contraction, Minervini, breakout, base, entry", bar=None, run=run,
    method=__doc__.split("Definitions", 1)[1].split("Decision bars")[0].strip())
