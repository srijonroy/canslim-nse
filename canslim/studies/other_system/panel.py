"""Joins renamed stocks, adjusts splits / bonuses, removes funds. usage: python panel.py DIR"""
import sys, glob, pickle
import numpy as np, pandas as pd
D = sys.argv[1]
x = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(D + "/2*.parquet"))], ignore_index=True)
x["r"] = x.series.map({"EQ": 0, "BE": 1, "BZ": 2}); x = x.sort_values(["sym", "date", "r"]).drop_duplicates(["sym", "date"])
fund = set(x[x["isin"].fillna("").str.startswith("INF")].sym) | {s for s in x.sym.unique() if "BEES" in s or "ETF" in s}
days = pd.DatetimeIndex(sorted(x.date.unique()))
g = x.groupby("sym"); first, last = g.first(), g.last()
ren = {}                                     # old -> new: the new symbol's first PREVCLOSE is the old one's last close
by = {}
for s, r in first.iterrows(): by.setdefault(round(float(r.prev), 2), []).append((s, r.date))
for s, r in last.iterrows():
    if r.date >= days[-5]: continue
    i = days.get_loc(r.date); m = [t for t, d in by.get(round(float(r.close), 2), []) if t != s and 0 < days.get_loc(d) - i <= 5 and d > days[5]]
    if len(m) == 1 and r.close >= 5: ren[s] = m[0]
isn = x.dropna(subset=["isin"]).groupby("isin").sym.unique()
for a in isn:                                # same ISIN, two symbols that never overlap
    a = sorted(a, key=lambda s: first.at[s, "date"])
    for p, q in zip(a, a[1:]):
        if last.at[p, "date"] < first.at[q, "date"]: ren.setdefault(p, q)
def root(s):
    seen = set()
    while s in ren and s not in seen: seen.add(s); s = ren[s]
    return s
x["sym"] = x.sym.map({s: root(s) for s in x.sym.unique()}); x = x.sort_values(["sym", "date", "r"]).drop_duplicates(["sym", "date"])
print("renames joined", len(ren), "| funds removed", len(fund), "| symbols", x.sym.nunique(), flush=True)
CL = np.array([1/2, 1/3, 2/3, 1/4, 3/4, 4/5, 5/6, 1/5, 2/5, 1/6, 1/10, 1/20, 3/5, 1/100, 1/50])
ca = pd.concat([pd.read_json(f) for f in sorted(glob.glob("data/events/ca/*.json"))], ignore_index=True)
ca = ca[ca.subject.str.contains("bonus|split|sub-div|sub div|demerg|de-merg|arrangement|spin|capital reduction|fv ", case=False, na=False)]
ca["date"] = pd.to_datetime(ca.exDate, format="%d-%b-%Y", errors="coerce"); ca["sym"] = [root(s) for s in ca.symbol.str.strip()]
hit = pd.MultiIndex.from_frame(x[["sym", "date"]]).isin(pd.MultiIndex.from_frame(ca[["sym", "date"]].dropna()))
p = x.groupby("sym").close.shift(); ratio = (x.open / p).astype(float).fillna(1.0); near = CL[np.abs(np.log(ratio.values[:, None] / CL)).argmin(1)]
off = np.abs(near / ratio - 1)               # a fall of 45%+ between a close and the next open is always a corporate action
event = (ratio <= .55) | (hit & (ratio <= .92)) | ((x.date < "2010-01-01") & (ratio <= .80) & (off < .05))
x["m"] = np.where(event, np.where(off < (.15), near, ratio), 1.0)
print("corporate actions adjusted", int(event.sum()), "| other opens 20%+ lower, left as real", int((~event & (ratio <= .8)).sum()), flush=True)
x["k"] = x[::-1].groupby("sym").m.cumprod()[::-1] / x.m
x["ao"], x["ac"] = x.open * x.k, x.close * x.k
gold = x[x.sym == "GOLDBEES"].set_index("date")[["ao", "ac"]]
x = x[~x.sym.isin(fund)]; keep = x.groupby("sym").value.max(); x = x[x.sym.isin(keep[keep >= 5e6].index)]
W = {n: x.pivot(index="date", columns="sym", values=c).reindex(days).astype("float32") for n, c in (("o", "ao"), ("c", "ac"), ("raw", "close"), ("val", "value"))}
W["eq"] = x.assign(e=x.series == "EQ").pivot(index="date", columns="sym", values="e").reindex(days).fillna(False).astype(bool)
W["gold"] = gold.reindex(days); pickle.dump(W, open(D + "/panel.pkl", "wb")); print(W["c"].shape, gold.index[0], gold.ac.pct_change().abs().max())
