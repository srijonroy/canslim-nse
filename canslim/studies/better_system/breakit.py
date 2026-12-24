"""Attempts to break B3 (jumps after results, idle money in gold). usage: python breakit.py PANELDIR old|new"""
import sys; era = sys.argv[2]; sys.argv[2] = "none"
from jumps import *
a, b, cuts = (A, M, OLD2) if era == "old" else (M, Z, NEW); print("zero prices removed (open, close):", BAD, flush=True)
show(a, b, cuts); bk = []; base = jumps(a, b, gold=True, book=bk); line("B3 BASE", base, cuts)
for n in ("B1", "B2", "B4", "B5"): line("  " + n, cand2(n, a, b), cuts)
T = pd.DataFrame(bk, columns=["s", "i", "j", "m", "y"]); T["r"] = T.y / T.m - 1; T["pnl"] = T.y - T.m; yrs = (b - a) / 248
print(f"trades {len(T)} ({len(T) / yrs:.0f} a year), won {(T.r > 0).mean():.0%}, average {T.r.mean():.1%}, median {T.r.median():.1%}, median hold {(T.j - T.i).median():.0f}, in stocks {base.attrs['inv']:.0%}")
def big(s, i, j): x = C[i:j + 1, s]; x = x[np.isfinite(x)]; return np.max(x[1:] / x[:-1]) - 1 if len(x) > 1 else 0
print("biggest winners (name, bought, sold, gain, biggest one-day rise while held):")
for t in T.nlargest(12, "r").itertuples(): print(f"   {cols[t.s]:12s} {days[t.i].date()} {days[t.j].date()} {t.r:+7.0%} {big(t.s, t.i, t.j):+6.0%}")
jump = [(cols[t.s], str(days[t.i].date()), f"{big(t.s, t.i, t.j):+.0%}") for t in T.itertuples() if big(t.s, t.i, t.j) > .25]; print("held through a one-day rise over 25% (possible bad data):", jump, flush=True)
best = list(T.groupby("s").r.max().nlargest(5).index); best10 = list(T.groupby("s").r.max().nlargest(10).index)
for n, k in {"without its 5 best stocks": dict(drop=best), "without its 10 best stocks": dict(drop=best10), "double cost": dict(cost=.006), "1% a side": dict(cost=.01), "a day late": dict(late=1), "three days late": dict(late=3), "10 slots": dict(n=10), "15 slots": dict(n=15), "30 slots": dict(n=30),
             "stop 12%": dict(stop=.12), "trail 20%": dict(trail=.20), "trail 30%": dict(trail=.30), "no waiting after a sale": dict(cool=0), "delisted = 0": dict(haircut=1.), "jumps in season, no dates": dict(sig=JS), "any jump": dict(sig=J_)}.items(): line("  " + n, jumps(a, b, gold=True, **k), cuts)
q = [jumps(a, b, gold=True, rng=np.random.default_rng(k)) for k in range(30)]; g = np.array([cg(x) for x in q])
print(f"random stocks on the same days + gold, 30 runs: median {np.median(g):.1f}%, range {g.min():.1f} to {g.max():.1f}, worst fall median {np.median([dd(x) for x in q]):.1f}; B3 beats {(g < cg(base)).sum()} of 30", flush=True)
line("idle gold alone (no stocks)", gold_only(a, b), cuts); m4, i5 = cand("M4", a, b), bench(a, b)
def yr(e): v = pd.concat([pd.Series([e.iloc[0]]), e.resample("YE").last()]).values; return (v[1:] / v[:-1] - 1) * 100
print("by year, B3 / momentum+gold / Nifty 500:", "  ".join(f"{y} {p:+.0f}/{q_:+.0f}/{r:+.0f}" for y, p, q_, r in zip(sorted(set(days[a:b].year)), yr(base), yr(m4), yr(i5))))
w = 248; r = lambda e: e.values[w:] / e.values[:-w]; print(f"one-year periods behind the Nifty 500: {(r(base) < r(i5)).mean():.0%}, behind momentum+gold: {(r(base) < r(m4)).mean():.0%} | monthly correlation with momentum+gold {base.resample('ME').last().pct_change().corr(m4.resample('ME').last().pct_change()):.2f}")
