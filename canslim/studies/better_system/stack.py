"""Momentum, gold and US stocks together. Plan: data/tune/better-system/PLAN7.md. usage: python stack.py PANELDIR choose | check NAME | break NAME"""
import sys, os; jobs = sys.argv[2:]; sys.argv = [sys.argv[0], sys.argv[1], "none"]; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "other_system"))
from sims import *
Y = pd.read_parquet("data/tune/diversify/yahoo_raw.parquet")
def rupees(t):
    f = Y["INR=X"].dropna(); med = f.rolling(7, center=True, min_periods=3).median(); f = f.where((f / med - 1).abs() < .03).dropna()
    s = (Y[t].dropna() * f.reindex(Y.index).ffill()).dropna(); return s.reindex(s.index.union(days)).ffill().shift(1).reindex(days).pct_change(fill_method=None).fillna(0).values
G0 = W["gold"].ac.ffill().pct_change(fill_method=None).fillna(0).values; US = {"^NDX": rupees("^NDX"), "^GSPC": rupees("^GSPC")}; CAL = np.r_[0, np.diff(days.values).astype("timedelta64[D]").astype(int)]
# weights: momentum, US, gold fund, gold futures
MIX = {"M4": (.5, 0, .5, 0), "C1": (1 / 3, 1 / 3, 1 / 3, 0), "C2": (.5, .5, 0, .5), "C3": (1, 0, 0, .5), "C4": (.75, 0, 0, .75)}
def stack(m, w, prem=.073, us="^NDX", move=.004, cap=None):
    """m = daily value of the momentum book. Futures gains and losses go to cash and are evened out at the monthly reset."""
    p = days.searchsorted(m.index); R = np.c_[m.pct_change().fillna(0).values, US[us][p], G0[p], G0[p] - prem * CAL[p] / 365 * (G0[p] * 0 + 1)]; R[0] = 0
    if cap is not None:
        live = np.flatnonzero(G0[p] != 0)[0]
        for c in (1, 2, 3):
            a = live if c > 1 else 0; n = (m.index[-1] - m.index[a]).days / 365.25; tot = np.log1p(G0[p][a:] if c == 3 else R[a:, c]).sum() / n
            R[a:, c] = np.exp(np.log1p(R[a:, c]) - (tot - np.log(1 + cap)) * CAL[p][a:] / 365.25) - 1
    if G0[p][:30].any() == False: R[:np.flatnonzero(G0[p] != 0)[0], 3] = 0                  # no gold fund before March 2007: no premium either
    h = np.array(w[:3], float); cash = 1 - h.sum(); fut = float(w[3]); out = []; mo = m.index.month
    for i in range(len(R)):
        if i and mo[i] != mo[i - 1]:
            t = h.sum() + cash; new = t * np.array(w); cost = move * (np.abs(new[:3] - h).sum() / 2 + abs(new[3] - fut) / 2); h = new[:3].copy(); fut = new[3]; cash = t - h.sum() - cost
        cash += fut * R[i, 3]; fut *= 1 + G0[p][i]; h = h * (1 + R[i, :3]); out.append(max(h.sum() + cash, 1e-6))
    return pd.Series(out, index=m.index)
if __name__ == "__main__":
    S = mom(); a, b, cuts = (M, Z, NEW) if jobs[0] == "choose" else (A, M, OLD)
    if jobs[0] in ("choose", "check"):
        m = monthly(S, a, b); line("Nifty 500 + dividends", bench(a, b), cuts); line("M1 momentum alone", m, cuts); line("M4 old code", half_gold(m), cuts); p = days.searchsorted(m.index)
        for n, r in (("gold", G0), ("Nasdaq-100 in rupees", US["^NDX"]), ("S&P 500 in rupees", US["^GSPC"])): line(n, pd.Series(np.cumprod(1 + np.r_[0, r[p][1:]]), index=m.index), cuts)
        for n in (MIX if jobs[0] == "choose" else ["M4", jobs[1]]): line(n, stack(m, MIX[n]), cuts)
    else:
        w = MIX[jobs[1]]
        for a, b, cuts in ((M, Z, NEW), (A, M, OLD)):
            bk = []; m = monthly(S, a, b, book=bk); line(jobs[1], stack(m, w), cuts); B = pd.DataFrame(bk, columns=["s", "i", "j", "e", "x"]); top = list(B.assign(r=B.x / B.e).groupby("s").r.max().nlargest(5).index)
            line("  double cost", stack(monthly(S, a, b, cost=.006), w, move=.008), cuts); line("  a day late", stack(monthly(S, a, b, late=1), w), cuts); line("  futures premium 10%", stack(m, w, prem=.10), cuts); line("  S&P 500 instead", stack(m, w, us="^GSPC"), cuts)
            line("  without the 5 best stocks", stack(monthly(S, a, b, drop=top), w), cuts); line("  gold and US at 8% a year", stack(m, w, cap=.08), cuts); line("  M4 with gold at 8%", stack(m, MIX["M4"], cap=.08), cuts)
