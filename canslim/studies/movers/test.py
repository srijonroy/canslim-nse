"""Is the "on the move" list worth looking at? Plan: data/tune/movers/PLAN.md. usage: PYTHONPATH=. python canslim/studies/movers/test.py PANELDIR"""
import sys, pickle
import numpy as np, pandas as pd
from canslim.movers import runs
W = pickle.load(open(sys.argv[1] + "/panel.pkl", "rb")); c = W["c"].astype(float); days = c.index; val = W["val"].astype(float)
n5 = pd.read_parquet("data/indices/NIFTY 500.parquet").close.astype(float); n5 = n5[~n5.index.duplicated()].reindex(days).ffill()
med = val.fillna(0).rolling(50, min_periods=40).median(); seen = c.notna().rolling(252, min_periods=1).sum() >= 200
liq = W["eq"].fillna(False).astype(bool) & (W["raw"] >= 20) & seen; new = np.asarray(days >= "2015-06-01")[:, None]
liq &= pd.DataFrame(np.where(new, med.values >= 3e7, (med.rank(axis=1, ascending=False) <= 500).values), index=days, columns=c.columns)
R = runs(c, n5); f = c.ffill(); sd = c.ffill(limit=10).pct_change(fill_method=None).rolling(60, min_periods=50).std()
G, rel = R["on"] & liq, R["rel"]; a50 = val.fillna(0).rolling(50).mean(); V = a50 / a50.shift(50).rolling(150, min_periods=100).mean()
S = rel / (sd * np.sqrt(R["age"].clip(lower=1))); pr = lambda x: x.where(G).rank(axis=1, pct=True)
K = {"G gain": rel, "S steady": S, "V value": V, "A average": pr(rel) + pr(S) + pr(V), "F least stretched": -R["ext"]}
H = 126; fwd = f.shift(-H) / f - 1; best = f[::-1].rolling(H, min_periods=H).max()[::-1].shift(-1) / f - 1; ok = liq & fwd.notna()
wk = pd.Series(range(len(days)), index=days).groupby([days.isocalendar().year.values, days.isocalendar().week.values]).max().values
def top(score, n=25): return score.where(G).rank(axis=1, ascending=False, method="first") <= n
def measure(m, a, b):
    i = [k for k in wk if pd.Timestamp(a) <= days[k] <= pd.Timestamp(b) and k < len(days) - H - 1]; M = (m & ok).values[i]; P = ok.values[i]; B, F = best.values[i], fwd.values[i]
    base = np.nanmedian(np.where(P, F, np.nan), axis=1)[:, None]; rate = lambda Q: np.mean(B[Q] >= .5)
    pool = np.array([np.mean(B[k][P[k]] >= .5) for k in range(len(i))]); w = M.sum(1)
    x = np.where(M, F - base, np.nan); by = pd.Series(np.nanmean(x, axis=1)[w > 0])                                      # weekly mean, for a rough t (26 overlapping weeks)
    return dict(per_week=w.mean(), hit=rate(M) * 100, pool=np.average(pool, weights=w) * 100, lift=rate(M) / np.average(pool, weights=w), med=np.nanmedian(F[M]) * 100, pool_med=np.nanmedian(np.repeat(base, M.shape[1], 1)[M]) * 100,
                mean_x=np.nanmean(x) * 100, t=by.mean() / by.std() * (len(by) / 26) ** .5, down20=np.mean(F[M] <= -.2) * 100, pool_down20=np.mean(F[P] <= -.2) * 100)
def show(nm, m, a, b): d = measure(m, a, b); print(f"{nm:20s} {d['per_week']:5.0f} a week | rose 50%+: {d['hit']:4.1f}% vs {d['pool']:4.1f}% = {d['lift']:.2f}x | 6m median {d['med']:5.1f}% vs {d['pool_med']:5.1f}% | mean lead {d['mean_x']:4.1f} pts (t {d['t']:.1f}) | fell 20%+: {d['down20']:.0f}% vs {d['pool_down20']:.0f}%", flush=True); return d
print("CHOOSE 2016-22"); res = {k: show(k, top(s), "2016-01-01", "2022-12-31") for k, s in K.items()}; show("(everything on the move)", G, "2016-01-01", "2022-12-31")
w = max(res, key=lambda k: res[k]["hit"]); print("\nWINNER", w); m = top(K[w])
for nm, a, b in (("CHECK 2023-26", "2023-01-01", "2026-10-01"), ("CHECK 2006-15", "2006-01-01", "2015-12-31")):
    print(nm); d = show(w, m, a, b); print("   ", "PASS" if d["lift"] >= 1.5 and d["med"] > d["pool_med"] else "FAIL"); show("(everything on the move)", G, a, b)
print("\nBIG WINNERS: doubled within 252 sessions of a low, liquid at the low")
C, L = f.values, liq.values; on25, onall = m.values, G.values; rows = []
for j in range(C.shape[1]):
    t = 252; x = C[:, j]
    while t < len(days) - 2:
        if not L[t, j] or not np.isfinite(x[t]): t += 1; continue
        z = x[t:t + 253]
        if np.nanmin(z[:21]) < z[0] or np.nanmax(z) < 2 * z[0]: t += 1; continue
        e = t + int(np.nanargmax(z)); half = t + int(np.argmax(z >= 1.5 * z[0])); r = [days[t].year, z.max() / z[0] - 1]
        for q in (on25, onall): h = np.flatnonzero(q[t:e, j]); u = t + h[0] if len(h) else -1; r += [u >= 0 and u <= half, u >= 0, x[u] / x[t] - 1 if u >= 0 else np.nan, x[e] / x[u] - 1 if u >= 0 else np.nan]
        rows.append(r); t = e + 1
Q = pd.DataFrame(rows, columns=["y", "rise", "top_early", "top_ever", "top_at", "top_left", "all_early", "all_ever", "all_at", "all_left"])
for nm, z in (("2006-15", Q[Q.y <= 2015]), ("2016-22", Q[(Q.y >= 2016) & (Q.y <= 2022)]), ("2023-26", Q[Q.y >= 2023])):
    print(f"{nm}: {len(z)} winners, median rise {z.rise.median():.0%}. " + " | ".join(f"{n}: seen before +50% {z[p + '_early'].mean():.0%}, ever {z[p + '_ever'].mean():.0%}, first seen at +{z[p + '_at'].median():.0%}, rise left to the top {z[p + '_left'].median():.0%}" for n, p in (("best 25", "top"), ("whole list", "all"))))
