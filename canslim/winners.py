"""What did the big winners have in common BEFORE they ran? (user request, 2026-11-19 - a data analytics project)

Every 4 weeks from 2016 to Nov 2024, every liquid NSE stock is a row: ~45 traits known on that date (chart traits from
daily prices + the backtest cache's point-in-time rule values: RS, trend, profit/sales growth, acceleration, surprise,
ROE, institutions, group RS ...) and what happened next (entry at the next session's open):
  y4   best close within 2 years >= 4x the entry   (the user's "4x-5x" stocks)
  y2   best close within 12 months >= 2x the entry
  ex12 12-month return minus Nifty 500
Periods: FIND 2016-19 (traits are ranked here only), CHECK 2020-22, CLEAN 2023-Nov 2024 (labels run to 2026, after
every FIND label ends - the only fully untouched test).
Lift = winners found / winners expected, where "expected" uses that DATE's base rate, so a trait is not credited for
being common in a boom month (2020 had 4x the base rate of 2017).

usage: python -m canslim.winners build     -> data/winners/rows.parquet
       python -m canslim.winners analyze   -> data/winners/*.csv + summary.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "winners"
PERIODS = {"FIND 2016-19": ("2016-01-01", "2019-12-31"), "CHECK 2020-22": ("2020-01-01", "2022-12-31"),
           "CLEAN 2023-24": ("2023-01-01", "2024-12-31")}
H4, H2 = 504, 252

CHART = ["ret_1m", "ret_3m", "ret_6m", "ret_12m", "off_high", "off_low", "since_high", "maxdd_12m", "depth_60",
         "contraction", "hug20", "ext20", "ext50", "slope200", "above200", "trend_template", "vol_dryup", "updown_vol",
         "rsline_high", "vol60", "tight", "new_high", "vol_surge", "max_ret21", "ep_63", "ipo_2y", "price", "turnover",
         "rs_ibd", "mom_12_1", "mom_6_1", "ram", "prox_high"]
FUND = ["np_yoy", "sales_yoy", "accel", "sue", "streak", "ttm_cagr3", "npm_chg", "np_pos", "roe", "inst_chg",
        "days_since_ann"]
OTHER = ["group_rs", "on_list", "market_up"]
LABEL = {"ret_1m": "Return, last month", "ret_3m": "Return, last 3 months", "ret_6m": "Return, last 6 months",
         "ret_12m": "Return, last 12 months", "off_high": "Price / 52-week high", "off_low": "Price / 52-week low",
         "since_high": "Sessions since the 52-week high", "maxdd_12m": "Worst drop in the last year",
         "depth_60": "60-session range (base depth)", "contraction": "10-day range / 100-day range",
         "hug20": "Share of 40 sessions above the 20-day EMA", "ext20": "Distance above the 20-day EMA",
         "ext50": "Distance above the 50-day", "slope200": "200-day slope (20 sessions)",
         "above200": "Above the 200-day", "trend_template": "Trend template (50>150>200, rising)",
         "vol_dryup": "10-day volume / 50-day volume", "updown_vol": "Up-day / down-day volume (50 sessions)",
         "rsline_high": "RS line at a 52-week high", "vol60": "Volatility (60 sessions)", "tight": "Tightness (cache)",
         "new_high": "New 52-week high (cache)", "vol_surge": "Volume surge (cache)", "max_ret21": "Biggest 1-day jump, 21 sessions",
         "ep_63": "Earnings gap-up in the last 3 months", "ipo_2y": "Listed within the last 2 years",
         "price": "Share price", "turnover": "Daily traded value (size)", "rs_ibd": "RS rating",
         "mom_12_1": "Momentum 12-1", "mom_6_1": "Momentum 6-1", "ram": "Risk-adjusted momentum",
         "prox_high": "Proximity to the high (cache)", "np_yoy": "Profit growth, latest quarter yoy",
         "sales_yoy": "Sales growth, latest quarter yoy", "accel": "Profit growth accelerating",
         "sue": "Earnings surprise (SUE)", "streak": "Quarters of profit growth in a row", "ttm_cagr3": "3-year profit CAGR",
         "npm_chg": "Profit margin change yoy", "np_pos": "Profitable", "roe": "ROE", "inst_chg": "Institutional holding change",
         "days_since_ann": "Days since the last result", "group_rs": "Industry group RS", "on_list": "On the CAN SLIM list",
         "market_up": "Market in a confirmed uptrend"}


def _ep_panel(lab, c):
    P = lab.P
    o, v = P["open"], P["volume"]
    pc = c.shift(1)
    big = (o >= 1.03 * pc) & (c >= 1.07 * pc) & (v >= 3 * v.rolling(50, min_periods=40).mean().shift(1))
    win = np.zeros(c.shape, bool)
    idx = c.index
    for sym, f in lab.fund.items():
        if sym not in c.columns:
            continue
        pos = idx.searchsorted(pd.to_datetime(f["q"]["known"]).dropna().values)
        j = c.columns.get_loc(sym)
        for p_ in pos:
            win[p_:p_ + 2, j] = True
    return big.values & win


def build():
    from canslim.exp import Ctx
    ctx = Ctx()
    lab = ctx.lab
    P, S, U = lab.P, lab.S, lab.U
    O, H, L, C, V = (P[k] for k in ("open", "high", "low", "close", "volume"))
    days, syms = C.index, C.columns
    nifty = ctx.index("NIFTY 500").reindex(days).ffill()
    Ov, Hv, Lv, Cv, Vv, nv = O.values, H.values, L.values, C.values, V.values, nifty.values
    e20 = C.ewm(span=20, adjust=False, min_periods=20).mean().values
    s50 = C.rolling(50, min_periods=45).mean().values
    s150 = C.rolling(150, min_periods=140).mean().values
    s200 = C.rolling(200, min_periods=180).mean().values
    rng = ((H - L) / C).values
    ep = _ep_panel(lab, C)
    up = np.vstack([np.zeros((1, C.shape[1])), np.diff(Cv, axis=0)]) > 0
    first = np.argmax(~np.isnan(Cv), axis=0)
    weeks = ctx.score.index[(ctx.score.index >= "2016-01-01")]
    weeks = weeks[::4]
    on = ctx.score.notna()
    rows = []
    for d in weeks:
        k = days.searchsorted(d)
        if k + 1 >= len(days) or k < 260:
            continue
        liq = U.loc[d].values.astype(bool) & ~np.isnan(Cv[k])
        js = np.flatnonzero(liq)
        e = Ov[k + 1, js]
        ok = ~np.isnan(e)
        js, e = js[ok], e[ok]
        c = Cv[k, js]
        f4 = Cv[k + 1:k + 1 + H4, js]
        f2 = Cv[k + 1:k + 1 + H2, js]
        hw, lw, cw = Hv[k - 251:k + 1, js], Lv[k - 251:k + 1, js], Cv[k - 251:k + 1, js]
        with np.errstate(all="ignore"):
            hi = np.nanmax(hw, 0)
            runmax = np.fmax.accumulate(np.nan_to_num(cw, nan=-np.inf), 0)
            r = {
                "date": d, "sym": syms[js], "entry": e,
                "y4": np.where(len(f4) == H4, (np.nanmax(f4, 0) >= 4 * e).astype(float), np.nan),
                "x2y": np.where(len(f4) == H4, np.nanmax(f4, 0) / e, np.nan),
                "y2": np.where(len(f2) == H2, (np.nanmax(f2, 0) >= 2 * e).astype(float), np.nan),
                "ex12": (Cv[k + H2, js] / e - 1 - (nv[k + H2] / nv[k] - 1)) if k + H2 < len(days) else np.nan,
                "ret_1m": c / Cv[k - 21, js] - 1, "ret_3m": c / Cv[k - 63, js] - 1,
                "ret_6m": c / Cv[k - 126, js] - 1, "ret_12m": c / Cv[k - 251, js] - 1,
                "off_high": c / hi, "off_low": c / np.nanmin(lw, 0),
                "since_high": 251 - np.nanargmax(np.nan_to_num(hw, nan=-np.inf), 0).astype(float),
                "maxdd_12m": np.nanmin(cw / runmax, 0) - 1,
                "depth_60": np.nanmax(hw[-60:], 0) / np.nanmin(lw[-60:], 0) - 1,
                "contraction": np.nanmean(rng[k - 9:k + 1, js], 0) / np.nanmean(rng[k - 99:k + 1, js], 0),
                "hug20": np.nanmean(Cv[k - 39:k + 1, js] >= e20[k - 39:k + 1, js], 0),
                "ext20": c / e20[k, js] - 1,
                "slope200": s200[k, js] / s200[k - 20, js] - 1,
                "above200": (c > s200[k, js]).astype(float),
                "trend_template": ((c > s50[k, js]) & (s50[k, js] > s150[k, js]) & (s150[k, js] > s200[k, js])
                                   & (s200[k, js] > s200[k - 20, js])).astype(float),
                "vol_dryup": np.nanmean(Vv[k - 9:k + 1, js], 0) / np.nanmean(Vv[k - 49:k + 1, js], 0),
                "updown_vol": np.nansum(np.where(up[k - 49:k + 1, js], Vv[k - 49:k + 1, js], 0), 0)
                              / np.nansum(np.where(~up[k - 49:k + 1, js], Vv[k - 49:k + 1, js], 0), 0),
                "rsline_high": ((c / nv[k]) >= np.nanmax(cw / nv[k - 251:k + 1, None], 0) * .999).astype(float),
                "ep_63": ep[k - 62:k + 1, js].any(0).astype(float),
                "age": (k - first[js]).astype(float), "price": c,
            }
        for f in S:
            r[f] = S[f].loc[d].values[js]
        r["on_list"] = on.loc[d].values[js].astype(float)
        r["market_up"] = float(lab.ms.get(d) == "CONFIRMED_UPTREND")
        r["industry"] = [lab.ind.get(s) for s in syms[js]]
        rows.append(pd.DataFrame(r))
        print(f"  {d.date()}  {len(js)} stocks", flush=True)
    R = pd.concat(rows, ignore_index=True)
    R["period"] = None
    for p, (a, b) in PERIODS.items():
        R.loc[(R.date >= a) & (R.date <= b), "period"] = p
    R = R.dropna(subset=["period"])
    OUT.mkdir(parents=True, exist_ok=True)
    R.to_parquet(OUT / "rows.parquet", index=False)
    print(f"{len(R)} rows, {R.date.nunique()} dates, {R.sym.nunique()} stocks; "
          f"4x rate {R.y4.mean() * 100:.1f}% ({R[R.y4 == 1].sym.nunique()} distinct stocks)")


def _expected(R, y):
    """per-row expected value of label y = that date's base rate."""
    return R.groupby("date")[y].transform("mean")


def lift_table(R, feats, y="y4"):
    """decile edges fixed on FIND; lift per decile per period = winners / date-expected winners."""
    R = R[R[y].notna()].copy()
    R["_exp"] = _expected(R, y)
    F = R[R.period == "FIND 2016-19"]
    out, summ = [], []
    for f in feats:
        x = R[f]
        if x.notna().mean() < .5:
            continue
        vals = F[f].dropna()
        if vals.nunique() <= 2:
            b = (x > vals.min()).astype(float).where(x.notna())
            labels = {0.0: "no", 1.0: "yes"}
        else:
            edges = np.unique(np.nanquantile(vals, np.linspace(0, 1, 11)))
            edges[0], edges[-1] = -np.inf, np.inf
            b = pd.Series(pd.cut(x, edges, labels=False), index=R.index)
            labels = {i: f"D{i + 1}" for i in range(len(edges) - 1)}
        R["_b"] = b
        t = R.dropna(subset=["_b"]).groupby(["period", "_b"]).agg(n=(y, "size"), hits=(y, "sum"), exp=("_exp", "sum"),
                                                                  med12=("ex12", "median"),
                                                                  bust=("ex12", lambda z: (z.dropna() <= -.3).mean()))
        t["lift"] = t.hits / t.exp
        t = t.reset_index()
        t["feature"] = f
        t["bin"] = t._b.map(labels)
        out.append(t.drop(columns="_b"))
        lf = t.pivot(index="_b", columns="period", values="lift")
        hits = t.pivot(index="_b", columns="period", values="hits")
        best = lf["FIND 2016-19"].idxmax()
        top, bot = lf.index.max(), lf.index.min()
        s = {"feature": f, "label": LABEL.get(f, f), "kind": "chart" if f in CHART else "earnings" if f in FUND else "other",
             "best bin (FIND)": labels[best]}
        for p in PERIODS:
            s[f"best-bin lift {p[:5]}"] = round(lf.at[best, p], 2) if p in lf else np.nan
        for p in PERIODS:
            s[f"top-bin lift {p[:5]}"] = round(lf.at[top, p], 2) if p in lf else np.nan
        s["bottom-bin lift FIND"] = round(lf.at[bot, "FIND 2016-19"], 2)
        s["winners in best bin (FIND)"] = int(hits.at[best, "FIND 2016-19"])
        md = t.pivot(index="_b", columns="period", values="med12")
        bu = t.pivot(index="_b", columns="period", values="bust")
        allmed = R.groupby("period").ex12.median()
        allbu = R.groupby("period").ex12.apply(lambda z: (z.dropna() <= -.3).mean())
        for p in PERIODS:
            if p in md:
                s[f"best-bin median 12m vs all (pts) {p[:5]}"] = round((md.at[best, p] - allmed[p]) * 100, 1)
                s[f"best-bin fell 30+ % {p[:5]}"] = round(bu.at[best, p] * 100, 1)
                s[f"all fell 30+ % {p[:5]}"] = round(allbu[p] * 100, 1)
        s["holds up"] = bool(all(lf.at[best, p] >= 1.5 for p in PERIODS if p in lf))
        summ.append(s)
    S = pd.DataFrame(summ)
    S["min best-bin lift"] = S[[c for c in S if c.startswith("best-bin lift")]].min(axis=1)
    return pd.concat(out, ignore_index=True), S.sort_values("min best-bin lift", ascending=False)


def _topk_lift(df, score, y, frac):
    """pick the top frac of stocks by score on each date; lift = their hit rate / that date's base rate."""
    d = df.assign(_s=score)
    r = d.groupby("date")._s.rank(ascending=False, pct=True)
    pick = d[r <= frac]
    base = d.groupby("date")[y].transform("mean")
    return (pick[y].sum() / base[pick.index].sum()), int(len(pick)), int(pick[y].sum()), pick.sym.nunique(), pick


def quality(pick, X):
    """how the picks did over 12 months vs Nifty 500, next to every stock on the same dates."""
    a, b = pick.ex12.dropna(), X.ex12.dropna()
    return {"median 12m vs Nifty (pts)": round(a.median() * 100, 1), "all stocks median": round(b.median() * 100, 1),
            "mean 12m vs Nifty (pts)": round(a.mean() * 100, 1), "all stocks mean": round(b.mean() * 100, 1),
            "fell 30+ pts behind %": round((a <= -.3).mean() * 100, 1), "all stocks fell 30+ %": round((b <= -.3).mean() * 100, 1)}


def models(R, y="y4"):
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.metrics import roc_auc_score
    R = R[R[y].notna()]
    chart = [f for f in CHART if f in R]
    fund = [f for f in FUND if f in R and R[f].notna().mean() > .5]
    sets = {"chart only": chart, "earnings only": fund, "chart + earnings": chart + fund + ["group_rs", "market_up"]}
    splits = {"train 2016-19": (["FIND 2016-19"], ["CHECK 2020-22", "CLEAN 2023-24"]),
              "train 2016-22": (["FIND 2016-19", "CHECK 2020-22"], ["CLEAN 2023-24"])}
    rows, imp = [], {}
    for sn, (tr, tes) in splits.items():
        T = R[R.period.isin(tr)]
        w = 1 / _expected(T, y).clip(lower=.005)              # weight rows so boom months do not dominate
        for mn, cols in sets.items():
            m = HistGradientBoostingClassifier(max_depth=3, learning_rate=.05, max_iter=300, min_samples_leaf=200,
                                               l2_regularization=1.0, random_state=0)
            m.fit(T[cols], T[y], sample_weight=w)
            for te in tes:
                X = R[R.period == te]
                p = m.predict_proba(X[cols])[:, 1]
                r = {"train": sn, "test": te, "traits": mn, "AUC": round(roc_auc_score(X[y], p), 3)}
                for frac in (.02, .05, .10):
                    lf, n, h, u, pk = _topk_lift(X, p, y, frac)
                    r[f"top {int(frac * 100)}% lift"] = round(lf, 2)
                    if frac == .05:
                        r["top 5% picks"], r["top 5% 4x hits"] = n, h
                        r["top 5% distinct 4x"] = pk[pk[y] == 1].sym.nunique()
                        r.update(quality(pk, X))
                rows.append(r)
                if sn == "train 2016-22" and mn == "chart + earnings":
                    from sklearn.inspection import permutation_importance
                    pi = permutation_importance(m, X[cols], X[y], scoring="roc_auc", n_repeats=3, random_state=0,
                                                max_samples=min(len(X), 15000))
                    imp = dict(zip(cols, pi.importances_mean))
                print(f"  {sn} -> {te:<14} {mn:<17} AUC {r['AUC']}  top5% lift {r['top 5% lift']}", flush=True)
    # benchmark: the CAN SLIM list itself
    for te in ("FIND 2016-19", "CHECK 2020-22", "CLEAN 2023-24"):
        X = R[R.period == te]
        on = X[X.on_list == 1]
        base = _expected(X, y)
        rows.append({"train": "-", "test": te, "traits": "CAN SLIM list (the live rules)", "AUC": np.nan,
                     "top 5% lift": round(on[y].sum() / base[on.index].sum(), 2), "top 5% picks": len(on),
                     "top 5% 4x hits": int(on[y].sum()), "top 5% distinct 4x": on[on[y] == 1].sym.nunique(), **quality(on, X)})
    I = pd.DataFrame({"feature": list(imp), "importance (AUC drop)": list(imp.values())})
    I["label"] = I.feature.map(lambda f: LABEL.get(f, f))
    I["kind"] = I.feature.map(lambda f: "chart" if f in CHART else "earnings" if f in FUND else "other")
    return pd.DataFrame(rows), I.sort_values("importance (AUC drop)", ascending=False)


def tree_rules(R, y="y4"):
    """a depth-3 tree on FIND for readable rules; each leaf's lift in every period."""
    from sklearn.tree import DecisionTreeClassifier
    R = R[R[y].notna()].copy()
    cols = [f for f in CHART + FUND + ["group_rs"] if f in R and R[f].notna().mean() > .5]
    F = R[R.period == "FIND 2016-19"]
    med = F[cols].median()
    t = DecisionTreeClassifier(max_depth=3, min_samples_leaf=300, random_state=0)
    t.fit(F[cols].fillna(med), F[y], sample_weight=1 / _expected(F, y).clip(lower=.005))
    R["_leaf"] = t.apply(R[cols].fillna(med))
    R["_exp"] = _expected(R, y)
    tr = t.tree_
    paths = {}

    def walk(n, conds):
        if tr.children_left[n] == -1:
            paths[n] = " AND ".join(conds) or "all"
            return
        f, th = cols[tr.feature[n]], tr.threshold[n]
        walk(tr.children_left[n], conds + [f"{LABEL.get(f, f)} <= {th:.3g}"])
        walk(tr.children_right[n], conds + [f"{LABEL.get(f, f)} > {th:.3g}"])
    walk(0, [])
    g = R.groupby(["_leaf", "period"]).agg(n=(y, "size"), hits=(y, "sum"), exp=("_exp", "sum"),
                                           med12=("ex12", "median"), bust=("ex12", lambda x: (x.dropna() <= -.3).mean()))
    g["lift"] = (g.hits / g.exp).round(2)
    g["med12"] = (g.med12 * 100).round(1)
    g["bust"] = (g.bust * 100).round(1)
    L = (g.lift.unstack().join(g.n.unstack().add_prefix("rows ")).join(g.hits.unstack().add_prefix("4x "))
         .join(g.med12.unstack().add_prefix("median 12m vs Nifty ")).join(g.bust.unstack().add_prefix("fell 30+ behind % ")))
    L.insert(0, "rule", L.index.map(paths))
    return L.sort_values("FIND 2016-19", ascending=False).reset_index(drop=True)


def winner_catalog(R):
    W = R[R.y4 == 1].sort_values("date").groupby("sym").first().reset_index()
    keep = ["sym", "industry", "date", "entry", "x2y", "on_list", "rs_ibd", "off_high", "ret_6m", "trend_template",
            "hug20", "contraction", "since_high", "ipo_2y", "np_yoy", "sales_yoy", "accel", "roe", "turnover", "price", "ep_63"]
    return W[keep].rename(columns={"sym": "symbol", "date": "first date a 4x lay ahead", "x2y": "best within 2y (x)"})


def analyze():
    R = pd.read_parquet(OUT / "rows.parquet")
    R["turnover"] = np.log10(R.turnover)
    kmax = R.groupby("date").age.transform("max")           # stocks present since the data starts have age == k
    R["ipo_2y"] = ((R.age < kmax - 5) & (R.age <= 500)).astype(float).where(kmax >= 520)
    feats = CHART + FUND + OTHER
    print("lift tables ...", flush=True)
    D4, S4 = lift_table(R, feats, "y4")
    D2, S2 = lift_table(R, feats, "y2")
    D4.to_csv(OUT / "lift_deciles_4x.csv", index=False)
    S4.to_csv(OUT / "traits_4x.csv", index=False)
    S2.to_csv(OUT / "traits_2x.csv", index=False)
    print(S4.head(15)[["label", "best bin (FIND)", "best-bin lift FIND ", "best-bin lift CHECK", "best-bin lift CLEAN",
                       "holds up"]].to_string(index=False), flush=True)
    print("models ...", flush=True)
    M, I = models(R)
    M.to_csv(OUT / "models.csv", index=False)
    I.to_csv(OUT / "importance.csv", index=False)
    print(M.to_string(index=False))
    print(I.head(15).to_string(index=False))
    T = tree_rules(R)
    T.to_csv(OUT / "tree_rules.csv", index=False)
    print(T.to_string())
    W = winner_catalog(R)
    W.to_csv(OUT / "winners_4x.csv", index=False)
    base = R.groupby("period").agg(rows=("sym", "size"), dates=("date", "nunique"), rate4=("y4", "mean"),
                                   rate2=("y2", "mean"))
    base["distinct 4x stocks"] = R[R.y4 == 1].groupby("period").sym.nunique()
    json.dump({"base": base.reset_index().to_dict("records"), "n_rows": len(R), "n_winners": int(W.symbol.nunique())},
              open(OUT / "summary.json", "w"), default=str, indent=1)
    print(base)


if __name__ == "__main__":
    {"build": build, "analyze": analyze}[sys.argv[1]]()
