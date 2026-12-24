"""This year traded day by day from 1 January in cash: today's rule (sell after 3 scans off the list) against selling at the first scan off it.
usage: python this_year.py LIVE.pkl PARTS.npz"""
import sys

import less_traded as L
import numpy as np
import pandas as pd
from trade import cagr, run

L.init(*sys.argv[1:3])
D = L.G["D"]
S, days = D["syms"], D["days"]
A, B = "2026-01-01", "2026-12-23"
RULES = {"sell after 3 scans off (now)": {}, "sell at the first scan off": dict(confirm=1), "sell when out of the top 10": dict(confirm=1, keep_rank=10)}


def go(start=A, end=B, both=False, book=None, **k):
    return run(D, gold=both, gaps=both, start=start, end=end, shut_buy=L.G["up"], shut_sell=L.G["down"], book=book, **k)


n5 = pd.Series(D["n5"], index=days).ffill()
ix = pd.read_parquet("data/prices/NSE_NIFTY50-INDEX.parquet")["close"]
ix.index = pd.to_datetime(ix.index)
i0 = days.searchsorted(pd.Timestamp(A))
print("first day", days[i0].date(), "last", days[-1].date(), "| days in an uptrend", int(D["up"][i0:].sum()), "of", len(days) - i0)
M = {}
for both in (False, True):
    for n, k in RULES.items():
        b = []
        e = go(both=both, book=b, **k)
        T = pd.DataFrame(b, columns=["s", "gap", "i", "o", "e", "x", "paid", "got", "why"])
        T["sym"], T["r"], T["rs"] = [S[s] for s in T.s], T.got / T.paid - 1, (T.got - T.paid) * 1e6
        T["in"], T["out"] = [days[i].date() for i in T.i], [days[int(o)].date() if o == o and o is not None else "held" for o in T.o]
        name = ("with gap-ups + gold, " if both else "our system, ") + n
        M[name] = (e.resample("ME").last().pct_change().fillna(e.resample("ME").last().iloc[0] - 1) * 100).round(1)
        c = T[T.out != "held"]
        print(f"\n{name}: {e.iloc[-1] * 100 - 100:+.1f}% | worst fall {(e / e.cummax() - 1).min() * 100:.1f}% | {len(T)} buys, {len(c)} sold, {(c.r > 0).mean():.0%} of them at a profit, avg win {c.r[c.r > 0].mean():+.1%}, avg loss {c.r[c.r <= 0].mean():+.1%} | closed Rs {c.rs.sum():,.0f}, still held Rs {T.rs[T.out == 'held'].sum():,.0f}")
        if not both:
            print("  RPEL:", [(str(r["in"]), round(r.e, 1), str(r.out), round(r.x, 1), f"{r.r:+.1%}", r.why) for _, r in T[T.sym == "RPEL"].iterrows()])
            g = T.groupby("sym").rs.sum().sort_values()
            print("  best", g.tail(4).round(-2).astype(int).to_dict(), "worst", g.head(4).round(-2).astype(int).to_dict(), "| on 23 Dec holds", sorted(T.sym[T.out == "held"]))
            T.to_csv(f"data/tune/better-system/this_year_{k.get('confirm', 3)}_{k.get('keep_rank', 30)}.csv", index=False)
        R = [go(start=str(d.date()), both=both, **k).iloc[-1] * 100 - 100 for d in days[i0:i0 + 40:4]]
        print("  started on 10 other days in Jan-Feb:", f"{min(R):+.1f}% to {max(R):+.1f}%, middle {np.median(R):+.1f}%")
for n, z in (("Nifty 500", n5), ("Nifty 50", ix)):
    p, q = z[:"2025-12-31"].iloc[-1], z[A:B]
    M[n] = (pd.concat([pd.Series([p]), q.resample("ME").last()]).pct_change().iloc[1:] * 100).round(1)
    print(f"\n{n}: {q.iloc[-1] / p * 100 - 100:+.1f}% | worst fall {(q / q.cummax() - 1).min() * 100:.1f}%", end="")
Z = pd.DataFrame(M).T
Z.columns = [f"{c:%b}" for c in Z.columns]
print("\n\nmonth by month, %\n" + Z.to_string())
print("\n2016 to 23 Dec 2026, a year / 2016-22 / 2023-26 / worst fall")
for both in (False, True):
    for n, k in RULES.items():
        e = go(start="2016-01-01", both=both, **k)
        y = e.resample("YE").last().pct_change() * 100
        print(f"  {'gap-ups + gold, ' if both else 'our system, '}{n}: {cagr(e):.1f} / {cagr(e[:'2022']):.1f} / {cagr(e['2023':]):.1f} / {(e / e.cummax() - 1).min() * 100:.1f}")
