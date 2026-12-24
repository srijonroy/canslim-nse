"""PLAN17: new money whenever a chosen stock can't be paid, live code on the checked data. usage: python top_up.py LIVE.pkl PARTS.npz MKTDIR [start] [yes|no]"""
import contextlib
import io
import sys

with contextlib.redirect_stdout(io.StringIO()):
    import strong_gaps_live as S
    from strong_gaps_live import D, L, O, C, at, bars, cagr, dd, days, gaps, key, market, np, passing, pd, strong
    from more_money import setup
from canslim import gapfill, goldslice, newmix
from canslim.cashfund import Fund

X = S.__dict__.get("X") or __import__("strong_gaps").X
p = pd.read_parquet(f"{X['mkt']}/BTC-USD.parquet").close
btc = (p * X["fx"].reindex(p.index.union(X["fx"].index)).ffill().reindex(p.index)).dropna()
gold = pd.Series(D["gold"][:, 1], days).ffill().dropna()


def go(g, fund, strong, top_up, start="2016-01-01"):
    held = {}

    def closes(s, d):
        held.setdefault(d, set()).add(s)
        return float(C[at[d], s])

    def opens(s, prev):
        i = at[prev] + 1
        while i < len(days) and not (O[i, s] > 0):
            i += 1
        if i >= len(days) or L.G["down" if s in held.get(prev, ()) else "up"][i, s]:
            return None
        return days[i], float(O[i, s])
    P = {d: x for d, x in passing.items() if d >= start}
    r = gapfill.simulate(P, market, lambda s, d: int(D["ind"][s]) if D["ind"][s] >= 0 else None, g, opens, closes, fund, strong=strong, top_from=start if top_up else None)
    return pd.DataFrame(r["eq"]).set_index("date"), len(r["trades"])


def line(n, u, E=None, t=""):
    v = u.set_axis(pd.to_datetime(u.index))
    extra = "" if E is None else f" | put in Rs {E.added.iloc[-1] / 1e5:.1f} lakh, worth {E.equity.iloc[-1] / 1e5:.1f} lakh, extra money on {(E.added.diff() > 0).sum()} days | stocks held on average {E.n_pos.mean():.1f} | trades {t}"
    print(f"  {n:34} {cagr(v):6.1f} a year, worst fall {dd(v):.1f} | 16-22 {cagr(v[:'2022']):.1f}, 23-26 {cagr(v['2023':]):.1f}{extra}" if len(v) > 300 else f"  {n:34} {v.iloc[-1] / 1 - 1:+7.1%}, worst fall {dd(v):.1f}{extra}")


if __name__ == "__main__":
    for start in [sys.argv[4]] if len(sys.argv) > 4 else ("2016-01-01", "2026-01-01"):
        for top in [sys.argv[5] == "yes"] if len(sys.argv) > 5 else (False, True):
            print(f"\nfrom {start}, new money for a chosen stock: {'YES' if top else 'no (as now)'}")
            out = {}
            for n, a in (("our system", ({}, None, None)), ("picks + gap-ups + gold", (gaps, Fund(bars), None)), ("strong jumps first", (gaps, Fund(bars), strong))):
                E, t = go(*a, top, start)
                out[n] = E.unit
                line(n, E.unit, E, t)
            u = out["picks + gap-ups + gold"]
            line("80/20", pd.DataFrame(goldslice.simulate(u, Fund(bars), capital=1.0)["eq"]).set_index("date").equity)
            if start < "2020":
                r = btc.pct_change().fillna(0)
                q4, f = (1 + r - .75 * r["2016":].mean()).cumprod(), gold.pct_change().fillna(0)
                flat = (1 + f - f["2016":].mean() + .07 / 250).cumprod()
                line("new mix, Bitcoin a quarter", pd.DataFrame(newmix.simulate(u, q4, gold, capital=1.0)["eq"]).set_index("date").equity)
                line("new mix, that and flat gold", pd.DataFrame(newmix.simulate(u, q4, flat, capital=1.0)["eq"]).set_index("date").equity)
            line("new mix", pd.DataFrame(newmix.simulate(u, btc, gold, capital=1.0)["eq"]).set_index("date").equity)
