"""Slim, memory-mapped inputs for the grid (plan: data/tune/grid/PLAN.md).
usage: python -m canslim.studies.grid.prep WORKDIR        (WORKDIR/ref/gg.pkl from studies.gold_gaps.test prepare)"""
import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

A, Z = "2016-01-01", "2026-12-18"
LEVELS = {"prox_high": [.75, .80, .85, .90, .95], "np_yoy": [10, 15, 25, 40, 60], "sales": [10, 15, 20, 30], "ttm_cagr3": [0, 15, 25],
          "roe": [10, 15, 20, 25], "rs": [.70, .80, .90, .95], "turnover": [1e8, 2.5e8], "ext50": [.15, .25, .40]}


def main(w):
    from canslim import factors, tune
    from canslim.data import CACHE, ROOT
    from canslim.pickgold import gold_bars
    w = Path(w)
    lab = tune.Lab(daily=True)
    S, U, P = lab.S, lab.U, lab.P
    F = factors.price_factors(P)
    dates = S["rs_ibd"].loc[A:Z].index
    base = (U & lab.has_f)
    uni = U.loc[dates].fillna(False).astype(bool)
    keep = np.flatnonzero(uni.any().values)
    cols = np.array(P["close"].columns)[keep]
    f32 = lambda x: x.reindex(index=dates).iloc[:, keep].values.astype("float32")
    pct = lambda x: x.reindex(index=S["rs_ibd"].index).where(base).rank(axis=1, pct=True)
    rs = S["rs_ibd"].where(base).rank(axis=1, pct=True)
    X = {"O": P["open"].loc[dates].iloc[:, keep].values.astype("float64"), "C": P["close"].ffill().loc[dates].iloc[:, keep].values.astype("float64"),
         "vol60": f32(F["vol60"].ffill(limit=5))}
    b = base.loc[dates].iloc[:, keep].values
    M = {"base": b, "trend": b & (f32(S["trend"]) == 1), "npm_up": f32(S["npm_chg"]) > 0, "uni": uni.iloc[:, keep].values}
    c = P["close"]
    ma50, ma200 = c.rolling(50, min_periods=45).mean(), c.rolling(200, min_periods=180).mean()
    M["above50"], M["above200"] = (c > ma50).loc[dates].iloc[:, keep].values, (c > ma200).loc[dates].iloc[:, keep].values
    for k, L in LEVELS.items():
        for v in L:
            if k == "sales":
                x = (f32(S["sales_yoy"]) >= v) | (f32(S["streak"]) >= 2)
            elif k == "rs":
                x = rs.loc[dates].iloc[:, keep].values >= v
            elif k == "ext50":
                x = f32(F["ext50"]) <= v
            else:
                x = S[k].loc[dates].iloc[:, keep].values >= v
            M[f"{k}>={v}" if k != "ext50" else f"{k}<={v}"] = x
    M["rs>=0.6"] = rs.loc[dates].iloc[:, keep].values >= .6
    M["rs>=0.5"] = rs.loc[dates].iloc[:, keep].values >= .5
    e = (pct(S["np_yoy"]).fillna(.5) + pct(S["sue"]).fillna(.5) + pct(S["sales_yoy"]).fillna(.5)) / 3
    R = {"rs": rs, "mom_12_1": pct(F["mom_12_1"]), "mom_6_1": pct(F["mom_6_1"]), "risk_adj": pct(F["ram"]), "near_high": pct(S["prox_high"]),
         "earnings": e, "rs+earnings": (rs + e) / 2, "calm": pct(-F["vol60"]), "surprise": pct(S["sue"]), "small": pct(-S["turnover"])}
    for n, x in {**{f"X_{k}": v for k, v in X.items()}, **{f"M_{k}": v for k, v in M.items()},
                 **{f"R_{k}": f32(v) if k != "rs" else v.loc[dates].iloc[:, keep].values for k, v in R.items()}}.items():
        np.save(w / (n.replace(">=", "_ge_").replace("<=", "_le_").replace("+", "_and_") + ".npy"), np.ascontiguousarray(x))

    # gap-ups: every result date's two sessions, with sizes, so that any threshold can be applied later (same logic as gapfill.signals)
    C, ix = P["close"], P["close"].index
    pc, vx = C.shift(1), P["volume"] / P["volume"].rolling(50, min_periods=40).mean().shift(1)
    og, cg = (P["open"] / pc).values, (C / pc).values
    vx = vx.values
    col = {s: j for j, s in enumerate(C.columns)}
    at = {d: i for i, d in enumerate(dates)}
    slim = {j: k for k, j in enumerate(keep)}
    urs = S["rs_ibd"].where(U).rank(axis=1, pct=True)
    rows, kid = [], 0
    for s, f in lab.fund.items():
        if s not in col or "q" not in f or col[s] not in slim:
            continue
        j = col[s]
        for p0 in ix.searchsorted(pd.to_datetime(pd.Series(f["q"]["known"]).dropna()).values):
            kid += 1
            for n, p in enumerate((p0, p0 + 1)):
                if p < len(ix) and ix[p] in at and cg[p, j] >= 1.03 and og[p, j] >= 1.0 and vx[p, j] >= 1.2:
                    d = ix[p]
                    rows.append((kid, n, at[d], slim[j], og[p, j], cg[p, j], vx[p, j], bool(uni.iat[at[d], j]), urs.at[d, s], S["np_yoy"].at[d, s]))
    G = pd.DataFrame(rows, columns=["kid", "n", "i", "j", "og", "cg", "vx", "u", "rs", "np_yoy"])
    G.to_parquet(w / "gaps.parquet")

    # funds: morning fill and close for each scan date, exactly as cashfund.Fund answers
    ref = pickle.load(open(w / "ref" / "gg.pkl", "rb"))
    gold = ref["bars"]
    nb = gold_bars(pd.read_parquet(ROOT / "data" / "funds" / "NSE_NIFTYBEES-EQ.parquet")) if (ROOT / "data/funds/NSE_NIFTYBEES-EQ.parquet").exists() else None
    old = (1 + pd.read_parquet(ROOT / "data/tune/diversify/assets_daily.parquet").NIFTYBEES.fillna(0)).cumprod()
    if nb.index[0] > pd.Timestamp(A):
        cut = nb.index[0]
        old = old[old.index <= cut] * (nb.close.iloc[0] / old[:cut].iloc[-1])
        nb = pd.concat([pd.DataFrame({"fill": old, "close": old})[:cut - pd.Timedelta(days=1)], nb])
    print("niftybees from", nb.index[0].date(), "biggest move", round(nb.close.pct_change().abs().max() * 100, 1))
    k = pd.Series(1.06 ** ((dates - dates[0]).days / 365.25), index=dates)
    g8 = pd.Series(1.08 ** ((gold.index - gold.index[0]).days / 365.25), index=gold.index)
    both = pd.DataFrame({x: (gold[x] / gold.close.iloc[0]).reindex(dates).ffill() for x in ("fill", "close")})
    # half gold, half Nifty set back daily: return = mean of the two
    n2 = nb.reindex(dates).ffill()
    g2 = gold.reindex(dates).ffill()
    rc = (g2.close.pct_change().fillna(0) + n2.close.pct_change().fillna(0)) / 2
    rf = ((g2.fill / g2.close.shift() - 1).fillna(0) + (n2.fill / n2.close.shift() - 1).fillna(0)) / 2
    hc = (1 + rc).cumprod()
    both = pd.DataFrame({"fill": hc.shift().fillna(1) * (1 + rf), "close": hc})
    for name, bars in (("gold", gold), ("nifty", nb), ("liquid6", pd.DataFrame({"fill": k, "close": k})), ("gold8", pd.DataFrame({"fill": g8, "close": g8})), ("half_gold_nifty", both)):
        t = bars.index
        fill, close = np.full(len(dates), np.nan), np.full(len(dates), np.nan)
        for i, d in enumerate(dates):
            p = t.searchsorted(d, side="right") - 1
            close[i] = bars.close.iloc[p]
            if i:
                n = t.searchsorted(dates[i - 1], side="right")
                if n < len(t) and t[n] <= d:
                    fill[i] = bars.fill.iloc[n]
        np.save(w / f"F_{name}.npy", np.stack([fill, close]))
    st = lab.ms.loc[dates]
    n5 = pd.read_parquet(ROOT / "data/prices/NSE_NIFTY500-INDEX.parquet")["close"].astype(float)
    n5.index = pd.to_datetime(n5.index)
    n5 = n5[~n5.index.duplicated()].sort_index()
    ma = n5.rolling(200, min_periods=150).mean()
    np.save(w / "mk.npy", np.stack([np.ones(len(dates)), st.isin(["CONFIRMED_UPTREND", "UPTREND_UNDER_PRESSURE"]).values, (st == "CONFIRMED_UPTREND").values,
                                    (n5 > ma).reindex(dates).ffill().fillna(False).values, (n5 > n5.rolling(50).mean()).reindex(dates).ffill().fillna(False).values]).astype(bool))
    n5.reindex(dates).ffill().to_frame("nifty500").to_parquet(w / "bench.parquet")
    names = sorted({str(v) for v in lab.ind.values() if v})
    gi = {g: i for i, g in enumerate(names)}
    json.dump({"dates": [f"{d:%Y-%m-%d}" for d in dates], "syms": list(cols), "ind": [gi.get(str(lab.ind.get(s)), -1) if lab.ind.get(s) else -1 for s in cols], "ind_names": names},
              open(w / "meta.json", "w"))
    print("dates", len(dates), "stocks", len(cols), "result sessions", len(G), "| on base thresholds", ((G.og >= 1.03) & (G.cg >= 1.07) & (G.vx >= 3)).sum())


if __name__ == "__main__":
    main(sys.argv[1])
