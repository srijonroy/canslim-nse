"""After-tax estimate of R4 (half upgrades with idle money in gold, half momentum + gold), 2016-2026. usage: python tax_mix.py PANELDIR EVENTDIR old | all
Stock gains are taxed at each 31 March (losses carried forward, short-term loss against long-term gain). Gold gains are taxed once at the end at 12.5%: gold bought
and sold as idle money in between would in truth be taxed earlier and partly at the slab rate, so the result is a little too good."""
import sys; which = sys.argv[3]; sys.argv = sys.argv[:3] + ["harness_"]
from missed import *
def taxed(e, T):
    T = T.copy(); T["g"] = T.y - T.m; d = days[T.j]; T["fy"] = d.year + (d.month >= 4); T["long"] = (d - days[T.i]).days > 365; new = d >= "2024-07-23"
    T["rate"] = np.where(T.long, np.where(new, .125, np.where(d >= "2018-04-01", .10, 0.)), np.where(new, .20, .15)); keep = last = 1.; k = pd.Series(1., index=e.index); cs = cl = 0.
    for y, t in T.groupby("fy"):
        s_, l_ = t[~t.long], t[t.long]; s, l = s_.g.sum() + cs, l_.g.sum() + cl; rs = np.average(s_.rate, weights=s_.g.abs()) if len(s_) else 0; rl = np.average(l_.rate, weights=l_.g.abs()) if len(l_) else 0
        if s < 0 < l: u = min(-s, l); s += u; l -= u
        cs, cl = min(s, 0), min(l, 0); end = min(pd.Timestamp(f"{y}-03-31"), e.index[-1]); keep *= 1 - (max(s, 0) * rs + max(l, 0) * rl) / e[:end].iloc[-1]; k[e.index > end] = keep; last = keep
    k.iloc[-1] = last; return e * k
def end_gold(x, gain, share): x = x.copy(); x.iloc[-1] -= .125 * max(gain, 0) * share; return x
S = R if which == "old" else put(both()); cost = .003
bk = []; u = jumps(M, Z, sig=S, gold=True, book=bk, **X); B = pd.DataFrame(bk, columns=["s", "i", "j", "m", "y"]); gg = u.iloc[-1] - 1 - (B.y - B.m).sum(); un = end_gold(taxed(u, B), gg, 1.)      # open stocks count as gold here: both 12.5% if sold
mb = []; m = monthly(mom(), M, Z, book=mb); v = m.values; T = pd.DataFrame(mb, columns=["s", "i", "j", "p", "q"]); T["m"] = [v[max(i - M - 1, 0)] / 20 for i in T.i]; T["y"] = T.m * (1 - cost) ** 2 * T.q / T.p; mn = taxed(m, T)
g = gold_only(M, Z); h = half_gold(m); hn = half_gold(mn); hn.iloc[-1] *= 1 - .5 * .125 * (1 - g.iloc[0] / g.iloc[-1])
assert abs(cg(h) - 23.2) < .1 and abs(cg(hn) - 21.3) < .1, "does not match after_tax.py"
for n, a_, b_ in (("upgrades, idle money in gold", u, un), ("momentum + gold", h, hn), ("half and half", mix([u, h]), mix([un, hn]))): print(f"{n:32s} before tax {cg(a_):5.1f}%  after tax {cg(b_):5.1f}%  worst fall {dd(a_):6.1f}%", flush=True)
