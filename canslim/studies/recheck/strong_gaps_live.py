"""Backtest of the live code of canslim/strongjump.py (gapfill.simulate with `strong`) on the checked data, 2016 to 23 Dec 2026.
usage: python strong_gaps_live.py LIVE.pkl PARTS.npz MKTDIR"""
import contextlib
import io
import sys

with contextlib.redirect_stdout(io.StringIO()):
    from strong_gaps import A, B, D, L, cagr, dd, np, pd, rk, run
from canslim import gapfill
from canslim.cashfund import Fund

days, O, C = D["days"], D["O"], D["C"]
a, b = days.searchsorted(pd.Timestamp(A)), days.searchsorted(pd.Timestamp(B), side="right")
key = [f"{d:%Y-%m-%d}" for d in days]
at = {k: i for i, k in enumerate(key)}
bars = pd.DataFrame({"fill": D["gold"][:, 0], "close": D["gold"][:, 1]}, index=days).dropna()
passing = {key[i]: [int(s) for s in D["passing"][i]] for i in range(a, b)}
market = {key[i]: "CONFIRMED_UPTREND" if D["up"][i] else "CORRECTION" for i in range(a, b)}
gaps = {key[i]: [int(s) for s in g] for i, g in D["gaps"].items() if a <= i < b}
strong = {(d, s) for d, g in gaps.items() for s in g if rk[at[d] - 1, s] >= .8}


def live(strong, circuits=True):
    held = {}

    def closes(s, d):
        held.setdefault(d, set()).add(s)
        return float(C[at[d], s])

    def opens(s, prev):
        i = at[prev] + 1
        while i < len(days) and not (O[i, s] > 0):
            i += 1
        if i >= len(days) or (circuits and L.G["down" if s in held.get(prev, ()) else "up"][i, s]):      # no fill at a locked open
            return None
        return days[i], float(O[i, s])
    r = gapfill.simulate(passing, market, lambda s, d: int(D["ind"][s]) if D["ind"][s] >= 0 else None, gaps, opens, closes, Fund(bars), strong=strong)
    return pd.DataFrame(r["eq"]).assign(date=lambda x: pd.to_datetime(x.date)).set_index("date").equity, r["trades"]


if __name__ == "__main__":
    for circuits in (True, False):
        k = dict(shut_buy=L.G["up"], shut_sell=L.G["down"]) if circuits else {}
        for n, s, f in (("today's rules", None, None), ("strong jumps first", strong, (lambda i, j: rk[i - 1, j] >= .8, "room"))):
            e, t = live(s, circuits)
            r = run(D, start=A, end=B, strong_first=f, **k)
            print(f"{n:20} {'locked opens not filled' if circuits else 'all opens filled':24} live code {cagr(e):.1f} / {dd(e):.1f} (16-22 {cagr(e[:'2022']):.1f}, 23-26 {cagr(e['2023':]):.1f}, 2026 {(e.iloc[-1] / e[:'2025'].iloc[-1] - 1) * 100:+.1f})"
                  f" | test code {cagr(r):.1f} / {dd(r):.1f} | trades {len(t)}, strong jumps {sum((x['signal_date'], x['symbol']) in strong and x['bought_as'] == 'gap-up' for x in t)}, made room {sum('made room' in x['why'] for x in t)}")
