"""Equal thirds: informed stocks, momentum, gold. Plan: data/tune/better-system/PLAN3.md. usage: python thirds.py PANELDIR EVENTDIR new | old | random"""
import sys; which = sys.argv[3]; sys.argv[3] = "break_"; sys.argv = sys.argv[:4]
from informed import *
job = which          # informed.py has its own "job"
I = grid("insider", 0); S = R | I; a, b, cuts = (M12, M, CUT12) if job == "old" else (M, Z, NEW); w = 248
def inf(**k): return jumps(a, b, sig=S, **{"n": 40, **X, **k})
def mom_(**k): return monthly(mom(), a, b, **k)
g = gold_only(a, b); n5_, mi = bench(a, b), index("NIFTY MIDCAP150 MOMENTUM 50", .008, a, b)
def after_tax(e, T, cost_in):
    """T: s, i, j, m (paid), y (received). Tax is taken out at each 31 March; losses are carried forward."""
    T = T.copy(); T["g"] = T.y - T.m; d = days[T.j]; T["fy"] = d.year + (d.month >= 4); T["long"] = (d - days[T.i]).days > 365; new = d >= "2024-07-23"
    T["rate"] = np.where(T.long, np.where(new, .125, np.where(d >= "2018-04-01", .10, 0.)), np.where(new, .20, .15)); keep = last = 1.; k = pd.Series(1., index=e.index); cs = cl = 0.
    for y, t in T.groupby("fy"):
        s_, l_ = t[~t.long], t[t.long]; s = s_.g.sum() + cs; l = l_.g.sum() + cl; rs = np.average(s_.rate, weights=s_.g.abs()) if len(s_) else 0; rl = np.average(l_.rate, weights=l_.g.abs()) if len(l_) else 0
        if s < 0 < l: u_ = min(-s, l); s += u_; l -= u_
        cs, cl = min(s, 0), min(l, 0); end = min(pd.Timestamp(f"{y}-03-31"), e.index[-1]); keep *= 1 - (max(s, 0) * rs + max(l, 0) * rl) / e[:end].iloc[-1]; k[e.index > end] = keep; last = keep
    k.iloc[-1] = last; return e * k
if job in ("new", "old"):
    bk = []; i_ = inf(book=bk); mb = []; m_ = mom_(book=mb); e = mix([i_, m_, g])
    for n, x in (("Nifty 500 + dividends", n5_), ("Midcap150 Momentum 50 + 0.8%", mi), ("momentum + gold", cand("M4", a, b)), ("informed stocks alone", i_), ("THIRDS", e)): line(n, x, cuts)
    line("  double cost", mix([inf(cost=.006), mom_(cost=.006), g], .008), cuts); line("  a day late", mix([inf(late=1), mom_(late=1), g]), cuts)
    B = pd.DataFrame(bk, columns=["s", "i", "j", "m", "y"]); t1 = list(B.assign(r=B.y / B.m).groupby("s").r.max().nlargest(5).index); Mb = pd.DataFrame(mb, columns=["s", "i", "j", "p", "q"]); t2 = list(Mb.assign(r=Mb.q / Mb.p).groupby("s").r.max().nlargest(5).index)
    line("  no 5 best informed, no 5 best momentum", mix([inf(drop=t1), mom_(drop=t2), g]), cuts); line("  delisted = 0", mix([inf(haircut=1.), mom_(haircut=1.), g]), cuts); line("  without gold (half, half)", mix([i_, m_]), cuts); line("  gold earns nothing", mix([i_, m_, g * 0 + 1]), cuts)
    r = lambda x: x.values[w:] / x.values[:-w]; print(f"one-year periods behind: the Nifty 500 {(r(e) < r(n5_)).mean():.0%}, the midcap momentum index {(r(e) < r(mi)).mean():.0%}")
    yr = lambda x: (lambda v: (v[1:] / v[:-1] - 1) * 100)(pd.concat([pd.Series([x.iloc[0]]), x.resample("YE").last()]).values); print("by year, thirds / midcap momentum / Nifty 500:", "  ".join(f"{y} {p:+.0f}/{q:+.0f}/{z_:+.0f}" for y, p, q, z_ in zip(sorted(set(days[a:b].year)), yr(e), yr(mi), yr(n5_))))
    if job == "new":
        v = m_.values; Mb["m"] = [v[max(i - a - 1, 0)] / 20 for i in Mb.i]; Mb["y"] = Mb.m * .997 ** 2 * Mb.q / Mb.p; net = mix([after_tax(i_, B, 0), after_tax(m_, Mb, 0), g]); net.iloc[-1] *= 1 - .125 / 3 * (1 - g.iloc[0] / g.iloc[-1])
        et = lambda x, fee: ((1 + (x.iloc[-1] * np.exp(-fee * (b - a) / 248) - 1) * .875) ** (365.25 / (x.index[-1] - x.index[0]).days) - 1) * 100
        print(f"after tax (estimate): thirds {cg(net):.1f}%, midcap momentum fund {et(mi, .004):.1f}%, Nifty 500 fund {et(n5_, .002):.1f}%")
else:
    m_ = mom_(); e = mix([inf(), m_, g]); q = np.array([cg(mix([inf(rng=np.random.default_rng(k), match=match), m_, g])) for k in range(100)])
    print(f"2016-2026, random similar-sized stocks in the informed third: median {np.median(q):.1f}%, range {q.min():.1f} to {q.max():.1f}; thirds {cg(e):.1f}% beats {(q < cg(e)).sum()} of 100")
