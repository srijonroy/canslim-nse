"""Jumps after results, momentum and gold. Plan: data/tune/better-system/PLAN.md. usage: python jumps.py PANELDIR choose | check NAME"""
import sys, os, glob
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "other_system"))
from sims import *
BAD = (O <= 0).sum(), (C <= 0).sum(); O[O <= 0] = np.nan; C[C <= 0] = np.nan      # some old NSE files print 0: no trade at that price
cols = ff.columns; ci = {s: j for j, s in enumerate(cols)}
def result_days():
    """True where a session is the first on/after a results filing, or the next one. Old symbols are joined through the ISIN."""
    x = pd.concat([pd.read_parquet(f, columns=["date", "sym", "isin"]).dropna(subset=["isin"]).groupby(["sym", "isin"], as_index=False).date.max() for f in sorted(glob.glob(D + "/20*.parquet"))])
    x = x.groupby(["sym", "isin"], as_index=False).date.max().sort_values("date"); x["in"] = x.sym.isin(ci)
    new = x[x["in"]].groupby("isin").sym.last(); m = {s: s for s in ci}
    for s, i in zip(x.sym, x["isin"]):
        if s not in m and i in new.index: m[s] = new[i]
    global SYM; SYM = m
    r = pd.read_parquet("data/events/result_filings.parquet"); r = r[r.kind == "result"]; k = r.sym.map(m); ok = k.notna()
    print(f"results filings {len(r)}, matched to a stock {ok.mean():.0%}", flush=True)
    E = np.zeros(C.shape, bool); p = days.searchsorted(r.eff[ok].dt.normalize()); j = k[ok].map(ci).values
    for q in (p, p + 1): w = q < len(days); E[q[w], j[w]] = True
    md = days.month * 100 + days.day; s = np.zeros(len(days), bool)
    for a, b in ((110, 215), (410, 531), (710, 815), (1010, 1115)): s |= (md >= a) & (md <= b)
    return E, np.repeat(s[:, None], C.shape[1], 1)
E_, S_ = result_days(); real = (days >= "2012-01-10")[:, None]
pc = ff.shift(1).values; val = W["val"].fillna(0); vx = (val / val.rolling(50, min_periods=40).mean().shift(1)).values
U5 = ((rk <= 500) & (lq > 0) & (W["raw"] >= 20) & W["eq"]).values
with np.errstate(all="ignore"): J_ = (O >= 1.03 * pc) & (C >= 1.07 * pc) & (vx >= 3) & U5
JR, JS = J_ & np.where(real, E_, S_), J_ & S_; R6 = (ff / ff.shift(126) - 1).values
GO, GC = (W["gold"][k].astype(float) for k in ("ao", "ac")); GO, GC = GO.fillna(GC.ffill()).values, GC.ffill().values
def jumps(a, b, sig=JR, n=20, gold=False, cost=.003, late=0, stop=.08, trail=.25, cool=10, haircut=.5, drop=(), rng=None, book=None, hold=10**9, match=None):
    cash, gu, H, out, q, last = 1., 0., {}, [], {}, {}; pnl = fee = 0.; inv = []
    for i in range(a, b):
        go, come = q.pop(i, ([], []))
        for s in go:
            if s in H: H[s]["go"] = 1
        g = GO[i] if gold and np.isfinite(GO[i]) else None; idle = cash + (gu * g if g else 0); before = gu * g if g else 0
        for s in list(H):
            h = H[s]; x = None
            if i > alive[s] and alive[s] < len(days) - 6: x = h["p"] * (1 - haircut)
            elif h.get("go") and np.isfinite(O[i, s]): x = O[i, s] * (1 - cost)
            if x is not None: idle += h["n"] * x; last[s] = i; book is not None and book.append((s, h["i"], i, h["m"], h["n"] * x)); del H[s]
        worth = idle + sum(h["n"] * h["p"] for h in H.values())
        for s in come:
            if s in H or len(H) >= n or not np.isfinite(O[i, s]) or idle < worth / n * .5: continue
            m = min(worth / n, idle - .001 * before); H[s] = dict(n=m * (1 - cost) / O[i, s], p=O[i, s], e=O[i, s], k=O[i, s], i=i, m=m); idle -= m
        if g: idle -= abs(idle - before) * .001; gu, cash = idle / g, 0.
        else: cash = idle
        assert idle > -1e-9
        for s, h in H.items():
            if np.isfinite(C[i, s]): h["p"] = C[i, s]; h["k"] = max(h["k"], h["p"])
        st_ = sum(h["n"] * h["p"] for h in H.values()); w = cash + (gu * GC[i] if g else 0) + st_; out.append(w); inv.append(st_ / w)
        go = [s for s, h in H.items() if h["p"] <= h["e"] * (1 - stop) or h["p"] <= h["k"] * (1 - trail) or i - h["i"] >= hold]
        new = np.flatnonzero(sig[i])
        if match is not None and len(new): new = np.array(sorted({match(i, s, rng) for s in new}))      # random stock of similar traded value
        elif rng is not None and len(new): f = np.flatnonzero(U5[i]); new = rng.choice(f, min(len(new), len(f)), replace=False)
        new = sorted((s for s in new if s not in H and s not in drop and i - last.get(s, -99) > cool), key=lambda s: -np.nan_to_num(R6[i, s], nan=-9))
        q[i + 1 + late] = (go, new)
    e = pd.Series(out, index=days[a:b]); e.attrs["inv"] = float(np.mean(inv))
    if book is not None and not gold: assert abs(sum(y - m for *_, m, y in book) + sum(h["n"] * h["p"] - h["m"] for h in H.values()) - (out[-1] - 1)) < 1e-6, "books do not add up"
    return e
def mix(parts, cost=.004):
    """Equal parts, put back to equal at each month's first close."""
    R = np.column_stack([p.pct_change().fillna(0).values for p in parts]); k = R.shape[1]; v = np.full(k, 1 / k); m = parts[0].index.month; out = []
    for i in range(len(R)):
        if i and m[i] != m[i - 1]: t = v.sum(); v = np.full(k, (t - np.abs(v - t / k).sum() / 2 * cost) / k)
        v = v * (1 + R[i]); out.append(v.sum())
    return pd.Series(out, index=parts[0].index)
def gold_only(a, b): return pd.Series(np.nan_to_num(GC[a:b], nan=GC[np.isfinite(GC)][0]), index=days[a:b])
def cand2(n, a, b, cost=.003, late=0, **k):
    mo = lambda: monthly(mom(), a, b, cost=cost, late=late); ju = lambda **x: jumps(a, b, cost=cost, late=late, **{**k, **x})
    return {"B1": lambda: ju(n=10), "B2": lambda: ju(), "B3": lambda: ju(gold=True), "B4": lambda: mix([ju(), mo()]), "B5": lambda: mix([ju(), mo(), gold_only(a, b)])}[n]()
def index(name, div, a, b):
    s = pd.read_parquet(f"data/indices/{name}.parquet").close.astype(float).sort_index(); s = s[~s.index.duplicated()].reindex(days).ffill().iloc[a:b].bfill()
    return s / s.iloc[0] * np.exp(np.arange(b - a) / 248 * np.log(1 + div))
OLD2 = (("2006", "2007"), ("2008", "2009"), ("2010", "2011"), ("2012", "2015"))
def show(a, b, cuts):
    line("Nifty 500 + dividends", bench(a, b), cuts); line("Nifty500 Momentum 50 + 1%", index("NIFTY500 MOMENTUM 50", .01, a, b), cuts); line("Midcap150 Momentum 50 + 0.8%", index("NIFTY MIDCAP150 MOMENTUM 50", .008, a, b), cuts)
    line("momentum alone", cand("M1", a, b), cuts); line("momentum + gold (yesterday)", cand("M4", a, b), cuts)
if __name__ == "__main__":
    if sys.argv[2] == "choose":
        yr = days.year; print("jumps a year:", {y: int(JR[yr == y].sum()) for y in range(2016, 2027)}); show(M, Z, NEW)
        bk = []; e = jumps(M, Z, book=bk); T = pd.DataFrame(bk, columns=["s", "i", "j", "m", "y"]); r = T.y / T.m - 1
        print(f"B2 trades {len(T)}, won {(r > 0).mean():.0%}, average {r.mean():.1%}, median hold {(T.j - T.i).median():.0f} sessions, invested {e.attrs['inv']:.0%}")
        for n in ("B1", "B2", "B3", "B4", "B5"): e = cand2(n, M, Z); line(n, e, NEW); e.to_pickle(f"{sys.argv[3]}/{n}_new.pkl")
        line("  jumps in season, no dates", jumps(M, Z, sig=JS), NEW)
        q = [jumps(M, Z, rng=np.random.default_rng(k)) for k in range(15)]; print("random stocks on the same days, 15 runs: median %.1f%%, range %.1f to %.1f" % (np.median([cg(x) for x in q]), min(map(cg, q)), max(map(cg, q))))
    elif sys.argv[2] == "check":
        n = sys.argv[3]; show(A, M, OLD2); line(n, cand2(n, A, M), OLD2); line(n + " double cost", cand2(n, A, M, cost=.006), OLD2); line(n + " a day late", cand2(n, A, M, late=1), OLD2); line("  jumps alone (B2)", cand2("B2", A, M), OLD2)
