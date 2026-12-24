"""Rating upgrades and insider buys as portfolios. Plan: data/tune/better-system/PLAN2.md.
usage: python informed.py PANELDIR EVENTDIR choose | random_r | random_i | check NAME | random_old | break"""
import sys; EV, job = sys.argv[2], sys.argv[3]; name = sys.argv[4] if len(sys.argv) > 4 else ""; sys.argv = [sys.argv[0], sys.argv[1], "none"]
import jumps as Q
from jumps import *
U7 = ((rk <= 750) & (lq > 0) & (W["raw"] >= 20) & W["eq"]).values; RK = rk.values; above = (ff > ff.rolling(200, min_periods=190).mean()).values
def grid(f, quiet):
    d = pd.read_parquet(f"{EV}/{f}.parquet"); d = d.sort_values("pub"); d = d[~(d.groupby("sym")["pub"].diff() <= pd.Timedelta(days=quiet))] if quiet else d
    k = d.sym.map(Q.SYM); p = days.searchsorted(d["pub"].dt.normalize()); ok = k.notna().values & (p < len(days)); G = np.zeros(C.shape, bool); G[p[ok], k[ok].map(ci).values] = True
    print(f"{f}: {len(d)} events, {k.notna().mean():.0%} matched to a stock, {int((G & U7).sum())} liquid enough", flush=True); return G & U7
def match(i, s, rng): f = np.flatnonzero(U7[i] & (np.abs(RK[i] - RK[i, s]) <= 50)); return int(rng.choice(f))
X = dict(stop=1., trail=1., hold=248); M12 = days.searchsorted(pd.Timestamp("2012-01-02")); CUT12 = (("2012", "2013"), ("2014", "2015"))
def run(n, a, b, cost=.003, late=0, **k):
    r = lambda sig, **x: jumps(a, b, sig=sig, cost=cost, late=late, **{**X, **k, **x})
    return {"R1": lambda: r(R), "R2": lambda: r(R & above), "R3": lambda: r(R, gold=True), "R4": lambda: mix([r(R, gold=True), cand("M4", a, b, cost=cost, late=late)]),
            "I1": lambda: r(I, n=40), "I2": lambda: r(I & above, n=40)}[n]()
def luck(sig, a, b, n, tag):
    e = jumps(a, b, sig=sig, n=n, **X); q = [jumps(a, b, sig=sig, n=n, rng=np.random.default_rng(k), match=match, **X) for k in range(100)]; g = np.array([cg(x) for x in q])
    print(f"{tag}: {cg(e):.1f}% against random similar-sized stocks: median {np.median(g):.1f}%, range {g.min():.1f} to {g.max():.1f}, 95th {np.percentile(g, 95):.1f}; beats {(g < cg(e)).sum()} of 100", flush=True)
R = grid("upgrades", 180); I = grid("insider", 0) if job in ("choose", "random_i", "break") else None
if job == "choose":
    line("Nifty 500 + dividends", bench(M, Z), NEW); line("Midcap150 Momentum 50 + 0.8%", index("NIFTY MIDCAP150 MOMENTUM 50", .008, M, Z), NEW); line("momentum + gold", cand("M4", M, Z), NEW)
    for n in ("R1", "R2", "R3", "R4", "I1", "I2"):
        bk = []; e = run(n, M, Z, **({} if n == "R4" else {"book": bk})); line(n, e, NEW)
        if bk: r = pd.Series([y / m - 1 for *_, m, y in bk]); print(f"      {len(bk)} closed trades, won {(r > 0).mean():.0%}, average {r.mean():.1%}, median {r.median():.1%}, in stocks {e.attrs['inv']:.0%}")
elif job == "random_r": luck(R, M, Z, 20, "R1 2016-2026")
elif job == "random_i": luck(I, M, Z, 40, "I1 2016-2026")
elif job == "random_old": luck(R, M12, M, 20, "R1 2012-2015")
elif job == "check":
    line("Nifty 500 + dividends", bench(M12, M), CUT12); line("momentum + gold", cand("M4", M12, M), CUT12); line(name, run(name, M12, M), CUT12); line(name + " double cost", run(name, M12, M, cost=.006), CUT12); line(name + " a day late", run(name, M12, M, late=1), CUT12)
elif job == "break":
    for tag, sig, n in (("R1 upgrades", R, 20), ("I1 insider buys", I, 40)):
        bk = []; e = jumps(M, Z, sig=sig, n=n, book=bk, **X); line(tag, e, NEW); B = pd.DataFrame(bk, columns=["s", "i", "j", "m", "y"]); B["r"] = B.y / B.m - 1
        print("   biggest winners:", ", ".join(f"{cols[x.s]} {days[x.i].year} {x.r:+.0%}" for x in B.nlargest(8, "r").itertuples()))
        top = list(B.groupby("s").r.max().nlargest(10).index)
        for nm, k in {"without its 5 best stocks": dict(drop=top[:5]), "without its 10 best stocks": dict(drop=top), "double cost": dict(cost=.006), "a day late": dict(late=1), "a week late": dict(late=5), "held 6 months": dict(hold=124), "held 18 months": dict(hold=372), "half the slots": dict(n=n // 2), "twice the slots": dict(n=n * 2), "delisted = 0": dict(haircut=1.)}.items(): line("   " + nm, jumps(M, Z, sig=sig, **{"n": n, **X, **k}), NEW)
    print("R1 without 2022's upgrades:"); z22 = R.copy(); z22[days.year == 2022] = False; line("   R1", jumps(M, Z, sig=z22, **X), NEW)
