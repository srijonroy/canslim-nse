"""C1 of PLAN7 as it could really be held: with the NSE Nasdaq ETF, after tax, over rolling years. usage: python stack_real.py PANELDIR"""
import sys; sys.argv = [sys.argv[0], sys.argv[1], "none"]
from stack import *
import stack as K
etf = pd.read_parquet("data/tune/diversify/assets_daily.parquet").NASDAQ100.reindex(days).fillna(0).values; first = days.searchsorted(pd.Timestamp("2011-04-01"))
gap = pd.Series(np.cumprod(1 + etf[first:]) / np.cumprod(1 + US["^NDX"][first:]), index=days[first:]).rolling(5).median()
print("fund price against its index (1 = Apr 2011), end of year:", gap.groupby(gap.index.year).last().round(2).to_dict(), "| last", round(gap.iloc[-1], 2), gap.index[-1].date())
def taxed(e, T):                                                                          # same rules as tax_mix.py
    T = T.copy(); T["g"] = T.y - T.m; d = days[T.j]; T["fy"] = d.year + (d.month >= 4); T["long"] = (d - days[T.i]).days > 365; new = d >= "2024-07-23"
    T["rate"] = np.where(T.long, np.where(new, .125, np.where(d >= "2018-04-01", .10, 0.)), np.where(new, .20, .15)); keep = last = 1.; k = pd.Series(1., index=e.index); cs = cl = 0.
    for y, t in T.groupby("fy"):
        s_, l_ = t[~t.long], t[t.long]; s, l = s_.g.sum() + cs, l_.g.sum() + cl; rs = np.average(s_.rate, weights=s_.g.abs()) if len(s_) else 0; rl = np.average(l_.rate, weights=l_.g.abs()) if len(l_) else 0
        if s < 0 < l: u = min(-s, l); s += u; l -= u
        cs, cl = min(s, 0), min(l, 0); end = min(pd.Timestamp(f"{y}-03-31"), e.index[-1]); keep *= 1 - (max(s, 0) * rs + max(l, 0) * rl) / e[:end].iloc[-1]; k[e.index > end] = keep; last = keep
    k.iloc[-1] = last; return e * k
S = mom(); mb = []; m = monthly(S, M, Z, book=mb); v = m.values; T = pd.DataFrame(mb, columns=["s", "i", "j", "p", "q"]); T["m"] = [v[max(i - M - 1, 0)] / 20 for i in T.i]; T["y"] = T.m * .997 ** 2 * T.q / T.p; mn = taxed(m, T)
c, m4, n = stack(m, MIX["C1"]), stack(m, MIX["M4"]), bench(M, Z)
keep_index = US["^NDX"]; US["^NDX"] = etf; line("C1 with the NSE fund's own prices", stack(m, MIX["C1"]), NEW); US["^NDX"] = keep_index
def end(x, parts):                                                                        # gold and US taxed once at the end
    x = x.copy(); x.iloc[-1] *= 1 - sum(w * .125 * (1 - 1 / g) for w, g in parts); return x
gg, uu = np.prod(1 + G0[M:Z]), np.prod(1 + US["^NDX"][M:Z])
print("after tax, 2016 to Oct 2026: C1 %.1f%%  momentum + gold %.1f%%" % (cg(end(stack(mn, MIX["C1"]), [(1 / 3, gg), (1 / 3, uu)])), cg(end(stack(mn, MIX["M4"]), [(.5, gg)]))))
o = monthly(S, A, M); pr = {"2016-2026": (c, m4, n), "2006-2015": (stack(o, MIX["C1"]), stack(o, MIX["M4"]), bench(A, M))}
for w, (x, y, b) in pr.items():
    for yrs in (1, 3, 5):
        k = 248 * yrs; r = [pd.Series(z_.values).pct_change(k).dropna() for z_ in (x, y, b)]; print(f"{w} any {yrs} year(s): C1 behind the Nifty 500 in {(r[0] < r[2]).mean():.0%}, worst {r[0].min():.0%} (Nifty 500 {r[2].min():.0%}); momentum + gold behind in {(r[1] < r[2]).mean():.0%}")
    yr = lambda z_: (z_.groupby(z_.index.year).last() / z_.groupby(z_.index.year).last().shift(1).fillna(1) - 1).mul(100).round(0).astype(int).to_dict(); print("  C1 by year", yr(x)); print("  Nifty 500 ", yr(b))
