"""After-tax return of momentum and momentum + gold against index funds, 2016-2026. usage: python after_tax.py PANELDIR"""
import sys, os
sys.argv = [sys.argv[0], sys.argv[1], "none"]
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "other_system"))
from sims import *
a, b, cost = M, Z, .003; bk = []; e = monthly(mom(), a, b, book=bk); v = e.values
T = pd.DataFrame(bk, columns=["s", "i", "j", "p", "q"]); T["m"] = [v[max(i - a - 1, 0)] / 20 for i in T.i]     # equal slots, sized on the evening before
T["g"] = T.m * ((1 - cost) ** 2 * T.q / T.p - 1); d = days[T.j]; T["fy"] = d.year + (d.month >= 4); T["long"] = (d - days[T.i]).days > 365
new = d >= "2024-07-23"; T["rate"] = np.where(T.long, np.where(new, .125, np.where(d >= "2018-04-01", .10, 0.)), np.where(new, .20, .15))
keep = 1.; k = pd.Series(1., index=e.index); cs = cl = 0.; rows = []
for y, t in T.groupby("fy"):
    S, L = t[~t.long], t[t.long]; s, l = S.g.sum() + cs, L.g.sum() + cl; rs = np.average(S.rate, weights=S.g.abs()) if len(S) else 0; rl = np.average(L.rate, weights=L.g.abs()) if len(L) else 0
    if s < 0 < l: u = min(-s, l); s += u; l -= u                                         # a short-term loss may be set off against long-term gains
    cs, cl = min(s, 0), min(l, 0); tax = max(s, 0) * rs + max(l, 0) * rl; end = min(pd.Timestamp(f"{y}-03-31"), e.index[-1]); eq = e[:end].iloc[-1]
    keep *= 1 - tax / eq; k[e.index > end] = keep; last = keep; rows.append((y, round(tax / eq * 100, 1)))
k.iloc[-1] = last; n = e * k
print("realised gains %.2f of a total gain of %.2f (the rest is still open)" % (T.g.sum(), v[-1] - 1), "| share of gains short-term %.0f%%" % (T.g[~T.long].sum() / T.g.sum() * 100), "| tax as % of the portfolio by tax year", rows)
def idx(name, div, fee):
    s = pd.read_parquet(f"data/indices/{name}.parquet").close.astype(float).sort_index(); s = s[~s.index.duplicated()].reindex(days).ffill().iloc[a:b].bfill(); return s / s.iloc[0] * np.exp(np.arange(b - a) / 248 * np.log(1 + div - fee))
def end_tax(x, r=.125): x = x.copy(); x.iloc[-1] = 1 + (x.iloc[-1] - 1) * (1 - r); return x
gold = half_gold(pd.Series(1., index=days[a:b]), 1.0)
for nm, pre, post in (("momentum, 20 stocks", e, n), ("half momentum, half gold", half_gold(e), None), ("Nifty 500 fund, 0.2% fee", idx("NIFTY 500", .013, .002), None), ("Nifty500 Momentum 50 fund, 0.4% fee", idx("NIFTY500 MOMENTUM 50", .01, .004), None), ("Midcap150 Momentum 50 fund, 0.4% fee", idx("NIFTY MIDCAP150 MOMENTUM 50", .008, .004), None)):
    if nm.startswith("half"): post = half_gold(n); g = gold.iloc[-1]; post.iloc[-1] *= 1 - .5 * .125 * (1 - 1 / g)      # gold half taxed once, at the end
    elif post is None: post = end_tax(pre)
    print(f"{nm:40s} before tax {cg(pre):5.1f}%  after tax {cg(post):5.1f}%  worst fall {dd(pre):6.1f}%", flush=True)
