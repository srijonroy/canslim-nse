"""The candidates of data/tune/other-system/PLAN.md. usage: python sims.py DIR choose | check NAME"""
import sys, pickle
import numpy as np, pandas as pd
D = sys.argv[1]; W = pickle.load(open(D + "/panel.pkl", "rb")); days = W["c"].index
ff = W["c"].ffill(limit=10); O, C = W["o"].values.astype(float), W["c"].values.astype(float); n5 = pd.read_parquet("data/indices/NIFTY 500.parquet").close.astype(float)
n5 = n5[~n5.index.duplicated()].reindex(days).ffill(); up = (n5 > n5.rolling(200).mean()).values
lq = W["val"].fillna(0).rolling(126, min_periods=100).median(); rk = lq.rank(axis=1, ascending=False)
def universe(n=300): return ((rk <= n) & (lq > 0) & (W["raw"] >= 20) & W["eq"] & (W["c"].notna().rolling(252).sum() >= 235)).values
U = universe(); ret = ff.pct_change(fill_method=None); vol = ret.rolling(252, min_periods=230).std()
lastday = pd.Series(range(len(days)), index=days).groupby([days.year, days.month]).max().values
alive = np.array([(np.flatnonzero(np.isfinite(C[:, j])) if np.isfinite(C[:, j]).any() else np.array([-1]))[-1] for j in range(C.shape[1])])
def z(a): return (a.sub(a.mean(axis=1), axis=0)).div(a.std(axis=1), axis=0).clip(-3, 3)
u = pd.DataFrame(U, index=days, columns=ff.columns)
def mom(a=126, b=252, skip=21): return z((ff.shift(skip) / ff.shift(a) - 1).div(vol).where(u)) + z((ff.shift(skip) / ff.shift(b) - 1).div(vol).where(u))
def monthly(score, a, b, n=20, keep=40, filt=None, cost=.003, late=0, gold=False, haircut=.5, drop=(), book=None, off=0):
    """Signals at month-end closes, fills at the next open (+late days). Returns the daily value of 1 rupee."""
    S = score.values; cash, H, out = 1., {}, []; go, come = set(), []; G = W["gold"]; go_, gc = G.ao.values.astype(float), G.ac.values.astype(float); gu = 0.; tg = False; due = None; sig = set(min(x + off, len(days) - 1) for x in lastday); g_last = np.nan
    for i in range(a, b):
        if due == i:
            for s in go: 
                if s in H: H[s]["go"] = 1
        for s in list(H):
            h = H[s]
            if i > alive[s] and alive[s] < len(days) - 6: cash += h["n"] * h["p"] * (1 - haircut); del H[s]; continue
            if h.get("go") and np.isfinite(O[i, s]):
                cash += h["n"] * O[i, s] * (1 - cost); book is not None and book.append((s, h["i"], i, h["e"], O[i, s])); del H[s]
        if due == i:
            if gu and not tg and np.isfinite(go_[i]): cash += gu * go_[i] * .999; gu = 0.
            worth = cash + sum(h["n"] * h["p"] for h in H.values())
            for s in come:
                if np.isfinite(O[i, s]) and s not in H and cash > worth / n * .25: m = min(worth / n, cash); H[s] = dict(n=m * (1 - cost) / O[i, s], p=O[i, s], e=O[i, s], i=i); cash -= m
            if tg and not gu and np.isfinite(go_[i]) and cash > 0: gu = cash * .999 / go_[i]; cash = 0.
        for s, h in H.items():
            if np.isfinite(C[i, s]): h["p"] = C[i, s]
        if np.isfinite(gc[i]): g_last = gc[i]
        out.append(cash + sum(h["n"] * h["p"] for h in H.values()) + (gu * g_last if gu else 0))
        if i in sig or i == a:
            row = S[i].copy(); row[list(drop)] = np.nan; order = [s for s in np.argsort(-np.nan_to_num(row, nan=-1e9), kind="stable") if np.isfinite(row[s])]
            on = filt is None or filt[i]; top = set(order[:keep]); stay = [s for s in H if s in top] if on else []
            go = set(H) - set(stay); come = [s for s in order if s not in H][:max(n - len(stay), 0)] if on else []; tg = gold and not on; due = i + 1 + late
    return pd.Series(out, index=days[a:b])
def half_gold(e, w=.5):
    g = W["gold"].ac.ffill().reindex(e.index).pct_change(fill_method=None).fillna(0).values; r = e.pct_change().fillna(0).values; a, b, out = 1 - w, w, []; m = e.index.month
    for i in range(len(r)):
        if i and m[i] != m[i - 1]: t = a + b; mv = abs(b - w * t); a, b = (1 - w) * t - mv * .004, w * t
        a *= 1 + r[i]; b *= 1 + g[i]; out.append(a + b)
    return pd.Series(out, index=e.index)
def dips(a, b, cost=.003, late=0, slots=10, haircut=.5):
    d = ff.diff(); gain, loss = d.clip(lower=0).ewm(alpha=.5).mean(), (-d.clip(upper=0)).ewm(alpha=.5).mean(); rsi = (100 - 100 / (1 + gain / loss)).values
    t = ((ff > ff.rolling(200, min_periods=190).mean()).values) & U; m5 = ff.rolling(5).mean().values; cash, H, out, q = 1., {}, [], {}
    for i in range(a, b):
        go, come = q.pop(i, (set(), []))
        for s in go:
            if s in H: H[s]["go"] = 1
        for s in list(H):
            h = H[s]
            if i > alive[s] and alive[s] < len(days) - 6: cash += h["n"] * h["p"] * (1 - haircut); del H[s]
            elif h.get("go") and np.isfinite(O[i, s]): cash += h["n"] * O[i, s] * (1 - cost); del H[s]
        worth = cash + sum(h["n"] * h["p"] for h in H.values())
        for s in come:
            if s not in H and len(H) < slots and np.isfinite(O[i, s]) and cash > worth / slots * .25: m = min(cash, worth / slots); H[s] = dict(n=m * (1 - cost) / O[i, s], p=O[i, s], i=i); cash -= m
        for s, h in H.items():
            if np.isfinite(C[i, s]): h["p"] = C[i, s]
        out.append(cash + sum(h["n"] * h["p"] for h in H.values())); go = {s for s, h in H.items() if C[i, s] > m5[i, s] or i - h["i"] >= 10}; c = np.flatnonzero(t[i] & (rsi[i] < 10)) if up[i] else []
        q[i + 1 + late] = (go, sorted((s for s in c if s not in H), key=lambda s: rsi[i, s])[:slots])
    return pd.Series(out, index=days[a:b])
def cg(e): return ((e.iloc[-1] / e.iloc[0]) ** (365.25 / (e.index[-1] - e.index[0]).days) - 1) * 100
def dd(e): return (e / e.cummax() - 1).min() * 100
def bench(a, b): e = n5.iloc[a:b]; return e / e.iloc[0] * np.exp(np.arange(b - a) / 248 * np.log(1.013))
def cand(name, a, b, **k):
    s = mom() if name[0] == "M" else -vol.where(u)
    return {"M1": lambda: monthly(s, a, b, **k), "M2": lambda: monthly(s, a, b, filt=up, **k), "M3": lambda: monthly(s, a, b, filt=up, gold=True, **k),
            "M4": lambda: half_gold(monthly(s, a, b, **k)), "L1": lambda: monthly(s, a, b, **k), "D1": lambda: dips(a, b, **{x: y for x, y in k.items() if x in ("cost", "late")})}[name]()
def line(n, e, cuts): print(f"{n:34s}{cg(e):6.1f}%  worst {dd(e):6.1f}  ratio {cg(e) / -dd(e):4.2f} | " + "  ".join(f"{p} {cg(e[p:q]):5.1f}" for p, q in cuts), flush=True)
A, M, Z = days.searchsorted(pd.Timestamp("2006-01-02")), days.searchsorted(pd.Timestamp("2016-01-01")), len(days)
NEW, OLD = (("2016", "2019"), ("2020", "2022"), ("2023", "2026")), (("2006", "2007"), ("2008", "2009"), ("2010", "2012"), ("2013", "2015"))
if __name__ == "__main__":
    if sys.argv[2] == "choose":
        print("universe size, yearly:", dict(zip(range(2006, 2027), [int(U[days.year == y].sum(1).mean()) for y in range(2006, 2027)])))
        line("Nifty 500 + dividends", bench(M, Z), NEW)
        for n in ("M1", "M2", "M3", "M4", "L1", "D1"): line(n, cand(n, M, Z), NEW)
    else:
        n = sys.argv[3]; line("Nifty 500 + dividends", bench(A, M), OLD); line(n, cand(n, A, M), OLD); line(n + " double cost", cand(n, A, M, cost=.006), OLD); line(n + " a day late", cand(n, A, M, late=1), OLD)
