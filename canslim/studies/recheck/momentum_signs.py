"""Which sign spots momentum? Plan: data/tune/better-system/PLAN16.md. usage: python momentum_signs.py LIVE.pkl PARTS.npz MKTDIR"""
import sys

import less_traded as L
import numpy as np
import pandas as pd
from more_money import rupee, setup

X = setup(*sys.argv[1:4])
D, P = X["D"], L.G["P"]
days = D["days"]
C = pd.DataFrame(np.where(D["traded"], D["C"], np.nan)).ffill(limit=10).values
C = np.where(np.isfinite(C), C, D["C"])                                       # after a stock's last day: its last price
O = np.where(np.isfinite(D["O"]) & (D["O"] > 0), D["O"], np.nan)
liq = D["liq"] & D["traded"]
T, N = C.shape
f = lambda n, skip=0: np.vstack([np.full((n, N), np.nan), C[n - skip:T - skip] / C[:T - n] - 1])
top = lambda m, q=.9: pd.DataFrame(np.where(liq, m, np.nan)).rank(axis=1, pct=True).values >= q
rk = np.nan_to_num(pd.DataFrame(np.where(liq, P["rs"], np.nan)).rank(axis=1, pct=True).values)
c = pd.DataFrame(C)
first = lambda b: b & ~(pd.DataFrame(b.astype(float)).shift(1).rolling(60, min_periods=1).max().fillna(0).values > 0)
month = np.r_[False, days.month[1:] != days.month[:-1]]
state = lambda b: b & month[:, None] & liq
gap = np.zeros((T, N), bool)
for i, g in D["gaps"].items():
    gap[i, list(g)] = True
near = pd.DataFrame(gap.astype(float)).rolling(3, min_periods=1).max().values > 0
ret1 = f(1)
passing = np.zeros((T, N), bool)
for i, p in enumerate(D["passing"]):
    passing[i, p] = True
S = {"1  strongest 10% over 12 months": state(top(f(252, 21))), "2  strongest 10% over 6 months": state(top(f(126, 21))), "3  strongest 10% last month": state(top(f(21))),
     "4  first new 1-year high": first((C >= c.rolling(252, min_periods=200).max().values)) & liq, "5  first close above 200-day": first(C > c.rolling(200).mean().values) & liq,
     "6  up 5% on 3x volume, no results": (ret1 >= .05) & (D["vx"] >= 3) & ~near & liq, "7  results gap-up": gap, "8  just turning strong": state((rk >= .8) & (np.vstack([np.ones((21, N)), rk[:-21]]) < .5) & (np.vstack([np.zeros((21, N)), rk[:-21]]) > 0)),
     "9  our price rules alone": state(P["price"] & (rk >= .8)), "10 our full list": state(passing), "11 results gap-up, already strong": gap & (np.vstack([np.zeros((1, N)), rk[:-1]]) >= .8),
     "12 results gap-up, not yet strong": gap & (np.vstack([np.ones((1, N)), rk[:-1]]) < .8)}
a, b = days.searchsorted(pd.Timestamp("2016-01-01")), days.searchsorted(pd.Timestamp("2026-12-23"), side="right")
fwd, avg = {}, {}
for h in (21, 63, 126):
    e = np.full((T, N), np.nan)
    e[:T - 1 - h] = C[1 + h:] / O[1:T - h] - 1
    e[:, :] = np.where(e > 20, np.nan, e)
    fwd[h], avg[h] = e, np.nanmean(np.where(liq, e, np.nan), 1)
base = fwd[63][a:b][liq[a:b] & month[a:b, None]]
base = base[np.isfinite(base)]
print(f"any liquid stock: 3 months average {base.mean():+.1%}, up 30%+ {np.mean(base >= .3):.0%}, down 20%+ {np.mean(base <= -.2):.0%}\n")
print(f"{'sign':36} {'cases':>6} | more than the average stock over: 1 month 3 months 6 months | 16-22  23-26 (3 months)   t | up 30%+  down 20%+ | middle case")
for n, s in S.items():
    s = s.copy()
    s[:a] = s[b:] = False
    i, j = np.where(s)
    x = {h: fwd[h][i, j] - avg[h][i] for h in fwd}
    m = pd.Series(x[63]).groupby(days[i].to_period("M")).mean().dropna()
    r = m.values - m.mean()
    v = (r @ r + 2 * sum((1 - k / 3) * (r[k:] @ r[:-k]) for k in (1, 2))) / len(m) ** 2      # returns over 3 months overlap
    raw = fwd[63][i, j]
    raw = raw[np.isfinite(raw)]
    y = pd.Series(x[63], days[i])
    print(f"{n:36} {len(i):6} | {'':34}{np.nanmean(x[21]):+6.1%} {np.nanmean(x[63]):+8.1%} {np.nanmean(x[126]):+8.1%} | {y[:'2022'].mean():+6.1%} {y['2023':].mean():+6.1%}          {m.mean() / v ** .5:4.1f} | {np.mean(raw >= .3):6.0%} {np.mean(raw <= -.2):9.0%} | {np.nanmedian(x[63]):+.1%}")
print("\nwhole assets: average next month when above / below its own average line")
A = {"Nifty 500": pd.Series(D["n5"], days), "gold": pd.Series(D["gold"][:, 1], days).ffill(), "Bitcoin": rupee({**X, "idx": days}, "BTC-USD"), "Nasdaq": rupee({**X, "idx": days}, "QQQ")}
for n, z in A.items():
    o = []
    for k in (100, 200):
        up = (z > z.rolling(k).mean()).shift(1).fillna(False).astype(bool)[a:b]
        r = z.pct_change()[a:b]
        o.append(f"{k}-day: above {r[up].mean() * 21:+.1%}, below {r[~up].mean() * 21:+.1%} (above {up.mean():.0%} of days; 23-26 {r[up]['2023':].mean() * 21:+.1%} / {r[~up]['2023':].mean() * 21:+.1%})")
    print(f"  {n:10}", " | ".join(o))
