"""Half B3, half momentum + gold. An afterthought: both halves had already been seen on both periods. usage: python together.py PANELDIR old|new"""
import sys; era = sys.argv[2]; sys.argv[2] = "none"
from jumps import *
a, b, cuts = (A, M, OLD2) if era == "old" else (M, Z, NEW); n5_ = bench(a, b); w = 248
def behind(e, f): r = lambda x: x.values[w:] / x.values[:-w]; return f"{(r(e) < r(f)).mean():.0%}"
b3, m4 = jumps(a, b, gold=True), cand("M4", a, b); both = mix([b3, m4])
line("Nifty 500 + dividends", n5_, cuts); line("B3", b3, cuts); line("momentum + gold", m4, cuts); line("HALF EACH", both, cuts)
line("  double cost", mix([jumps(a, b, gold=True, cost=.006), cand("M4", a, b, cost=.006)], .008), cuts); line("  a day late", mix([jumps(a, b, gold=True, late=1), cand("M4", a, b, late=1)]), cuts)
q = [mix([jumps(a, b, gold=True, rng=np.random.default_rng(k)), m4]) for k in range(30)]; g = np.array([cg(x) for x in q])
print(f"random stocks instead of jumps, half each, 30 runs: median {np.median(g):.1f}%, range {g.min():.1f} to {g.max():.1f}, worst fall median {np.median([dd(x) for x in q]):.1f}; jumps beat {(g < cg(both)).sum()} of 30")
print("one-year periods behind the Nifty 500: half each", behind(both, n5_), "| momentum + gold", behind(m4, n5_), "| B3", behind(b3, n5_))
