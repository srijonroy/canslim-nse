import numpy as np
import pandas as pd

SP = r"C:\Project\asd\data\tune\diversify"
R = pd.read_parquet(SP + r"\assets_daily.parquet")


def idx(name):
    d = pd.read_parquet(f"C:/Project/asd/data/indices/{name}.parquet")
    if "bad_print" in d:
        d = d[~d["bad_print"].fillna(False).astype(bool)]
    s = d["close"].astype(float).dropna()
    s.index = pd.to_datetime(s.index)
    s = s[~s.index.duplicated()].sort_index()
    return s.pct_change()


_ix = {k: idx(n) for k, n in (("NIFTY50", "NIFTY 50"), ("GSEC10", "NIFTY 10 YR BENCHMARK G-SEC"),
                                 ("CASH", "NIFTY 1D RATE INDEX"))}
allidx = R.index.union(_ix["NIFTY50"].index)
R = R.reindex(allidx)
for k, r in _ix.items():
    # compound index returns onto the union calendar so no index day is dropped
    lvl = (1 + r.fillna(0)).cumprod().reindex(allidx.union(r.index)).ffill().reindex(allidx)
    R[k] = lvl.pct_change().where(allidx >= r.dropna().index.min())
print("bhav days missing vs Nifty calendar:", int(R.GOLDBEES.loc["2008":].isna().sum()))
R = R.loc["2007-01-01":"2026-10-01"]
cols = ["NIFTY50", "GOLDBEES", "SILVERBEES", "NASDAQ100", "HNGSNGBEES", "GSEC10", "CASH"]
names = {"NIFTY50": "Nifty 50", "GOLDBEES": "Gold", "SILVERBEES": "Silver", "NASDAQ100": "Nasdaq-100 (Rs)",
         "HNGSNGBEES": "Hang Seng", "GSEC10": "10y G-sec", "CASH": "Overnight cash"}
L = np.log1p(R[cols])


def period_ret(a, b, c):
    x = L[c].loc[a:b]
    return np.expm1(x.sum()) if x.notna().sum() > 0.8 * len(x) else np.nan


# A) calendar years
print("== A) Calendar-year returns (%)")
yr = pd.DataFrame({names[c]: np.expm1(L[c].groupby(L.index.year).sum(min_count=150)) * 100 for c in cols}).round(0)
print(yr.to_string())

# B) Nifty falls of 10%+ (peak -> trough), each asset over the same dates
print("\n== B) Nifty 50 falls of 10%+ : what each asset did over the same dates (%)")
lv = np.exp(L["NIFTY50"].fillna(0).cumsum())
eps, peak_d, peak_v, in_dd, trough_d, trough_v = [], lv.index[0], lv.iloc[0], False, None, None
for d, v in lv.items():
    if v >= peak_v:
        if in_dd and trough_v / peak_v - 1 <= -0.10:
            eps.append((peak_d, trough_d, trough_v / peak_v - 1))
        peak_d, peak_v, in_dd, trough_d, trough_v = d, v, False, d, v
    else:
        in_dd = True
        if v < trough_v:
            trough_d, trough_v = d, v
if in_dd and trough_v / peak_v - 1 <= -0.10:
    eps.append((peak_d, trough_d, trough_v / peak_v - 1))
rows = []
for a, b, dd in eps:
    r = {"from": f"{a:%Y-%m}", "to": f"{b:%Y-%m}"}
    for c in cols:
        x = period_ret(a, b, c)
        r[names[c]] = None if pd.isna(x) else round(x * 100)
    rows.append(r)
B = pd.DataFrame(rows)
print(B.to_string(index=False))

# C) monthly: Nifty down months
print("\n== C) Months when Nifty 50 fell: average return of each asset that month, and % of such months it was up")
M = pd.DataFrame({c: np.expm1(L[c].resample("ME").sum(min_count=15)) for c in cols})
for lab, mask in (("Nifty down >5%", M.NIFTY50 < -0.05), ("Nifty down 0-5%", (M.NIFTY50 < 0) & (M.NIFTY50 >= -0.05)),
                  ("Nifty up", M.NIFTY50 >= 0)):
    sub = M[mask]
    print(f"  {lab:16s} ({mask.sum():3d} months): " + " | ".join(
        f"{names[c]} {sub[c].mean()*100:+.1f}% (up {(sub[c].dropna() > 0).mean()*100:.0f}%)" for c in cols[1:]))
print("  correlation with Nifty (monthly): " + " | ".join(f"{names[c]} {M[c].corr(M.NIFTY50):+.2f}" for c in cols[1:]))

# D) simple mixes, rebalanced each January, from 2011-04 (all of Nifty / gold / Nasdaq / G-sec available)
print("\n== D) Mixes rebalanced every January, Apr 2011 - Sep 2026")
Rm = R[["NIFTY50", "GOLDBEES", "NASDAQ100", "GSEC10"]].loc["2011-04-01":].fillna(0)


def mix(w):
    v, vals, cur = 1.0, [], None
    h = None
    for d, r in Rm.iterrows():
        if h is None or (d.year != cur):
            h = {k: v * x for k, x in w.items()}
            cur = d.year
        h = {k: h[k] * (1 + r[k]) for k in h}
        v = sum(h.values())
        vals.append(v)
    s = pd.Series(vals, index=Rm.index)
    yrs = (s.index[-1] - s.index[0]).days / 365.25
    y = s.resample("YE").last().pct_change()
    y.iloc[0] = s.resample("YE").last().iloc[0] - 1
    return (s.iloc[-1] ** (1 / yrs) - 1) * 100, (s / s.cummax() - 1).min() * 100, y.min() * 100, (y < 0).sum()


for lab, w in (("100% Nifty", {"NIFTY50": 1}), ("100% Gold", {"GOLDBEES": 1}), ("100% Nasdaq-100", {"NASDAQ100": 1}),
               ("80 Nifty / 20 Gold", {"NIFTY50": .8, "GOLDBEES": .2}),
               ("70 Nifty / 30 Gold", {"NIFTY50": .7, "GOLDBEES": .3}),
               ("60 Nifty / 20 Gold / 20 Nasdaq", {"NIFTY50": .6, "GOLDBEES": .2, "NASDAQ100": .2}),
               ("50 Nifty / 20 Gold / 20 Nasdaq / 10 G-sec", {"NIFTY50": .5, "GOLDBEES": .2, "NASDAQ100": .2, "GSEC10": .1})):
    c, dd, wy, nneg = mix(w)
    print(f"  {lab:42s} {c:5.1f}%/yr  worst fall {dd:5.1f}%  worst year {wy:5.1f}%  losing years {nneg}")
