"""Attempts to break M4 (half momentum stocks, half gold). usage: python breakit.py DIR old|new"""
import sys; era = sys.argv[2]; sys.argv[2] = "none"
from sims import *
a, b, cuts = (A, M, OLD) if era == "old" else (M, Z, NEW); s = mom(); rng = np.random.default_rng(1)
idx = bench(a, b); gold = half_gold(pd.Series(1., index=days[a:b]), 1.0)
line("Nifty 500", idx, cuts); line("gold alone", gold, cuts); line("half Nifty 500, half gold", half_gold(idx), cuts)
book = []; base = monthly(s, a, b, book=book); line("momentum stocks alone", base, cuts); line("M4 BASE", half_gold(base), cuts)
R = []
for k in range(30):
    r = pd.DataFrame(np.where(U, rng.random(U.shape), np.nan), index=days); R.append(half_gold(monthly(r, a, b)))
print("random stocks + gold, 30 runs: median %.1f%%, range %.1f to %.1f, worst fall median %.1f" % (np.median([cg(e) for e in R]), min(map(cg, R)), max(map(cg, R)), np.median([dd(e) for e in R])), flush=True)
T = pd.DataFrame(book, columns=["s", "i", "j", "p", "q"]); best = T.assign(r=T.q / T.p).groupby("s").r.max().nlargest(5).index
print("sales a year %.0f, won %.0f%%, median hold %.0f sessions, names %s" % (len(T) / ((b - a) / 248), (T.q > T.p).mean() * 100, (T.j - T.i).median(), list(ff.columns[best])))
V = {"without its 5 best stocks": dict(drop=list(best)), "10 stocks": dict(n=10, keep=20), "15 stocks": dict(n=15, keep=30), "30 stocks": dict(n=30, keep=60), "no buffer": dict(keep=20), "wide buffer": dict(keep=60),
     "checked mid-month": dict(off=10), "checked 5 sessions later": dict(off=5), "a day late": dict(late=1), "three days late": dict(late=3), "double cost": dict(cost=.006), "delisted = 0": dict(haircut=1.)}
for n, k in V.items(): line("  " + n, half_gold(monthly(s, a, b, **k)), cuts)
for n, x in {"6-month only": z((ff.shift(21) / ff.shift(126) - 1).div(vol).where(u)), "12-month only": z((ff.shift(21) / ff.shift(252) - 1).div(vol).where(u)), "not divided by volatility": z((ff.shift(21) / ff.shift(252) - 1).where(u)) + z((ff.shift(21) / ff.shift(126) - 1).where(u))}.items(): line("  " + n, half_gold(monthly(x, a, b)), cuts)
for w in (.3, .4, .6): line(f"  {int(w * 100)}% gold", half_gold(base, w), cuts)
e = half_gold(base); y = e.resample("YE").last(); y = pd.concat([pd.Series([1.]), y]); i_ = pd.concat([pd.Series([1.]), idx.resample("YE").last()])
print("by year, M4 vs Nifty 500:", "  ".join(f"{d.year} {p:+.0f}/{q:+.0f}" for d, p, q in zip(e.resample("YE").last().index, (y.values[1:] / y.values[:-1] - 1) * 100, (i_.values[1:] / i_.values[:-1] - 1) * 100)))
e.to_pickle(f"{D}/m4_{era}.pkl")
