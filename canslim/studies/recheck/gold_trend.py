"""E2 (PLAN11.md): gold in rupees held only above its 200-day average, else 6% a year. usage: python gold_trend.py YAHOODIR LIVE.pkl"""
import json
import sys

import numpy as np
import pandas as pd

from trade import load, run, stats


def yahoo(f):
    r = json.load(open(f))["chart"]["result"][0]
    s = pd.Series(r["indicators"]["quote"][0]["close"], index=pd.to_datetime(r["timestamp"], unit="s").normalize()).dropna()
    return s[~s.index.duplicated(keep="last")]


def switch(g, n, wait=1, cost=.001):
    on = (g > g.rolling(n).mean()).shift(1 + wait).fillna(False).astype(bool) if n else pd.Series(True, index=g.index)
    r = g.pct_change().fillna(0).where(on, .06 / 252) - on.ne(on.shift()).astype(float) * cost
    return (1 + r).cumprod(), on


def line(e):
    r = e.pct_change().dropna()
    y = (e.index[-1] - e.index[0]).days / 365.25
    x = r - .06 / 252
    return f"{((e.iloc[-1] / e.iloc[0]) ** (1 / y) - 1) * 100:5.1f}% a year | worst fall {(e / e.cummax() - 1).min() * 100:6.1f}% | sharpe over 6% {x.mean() / r.std() * 252 ** .5:5.2f}"


g, fx = yahoo(sys.argv[1] + "/GC=F.json"), yahoo(sys.argv[1] + "/INR=X.json")
fx = fx[(fx / fx.rolling(9, center=True, min_periods=3).median() - 1).abs() < .05]           # bad prints
g = (g * fx.reindex(g.index, method="ffill")).dropna()
print("gold in rupees", g.index[0].date(), g.index[-1].date(), "biggest day", round(g.pct_change().abs().max() * 100, 1))
for a, b, t in ((None, "2015-12-31", "before 2016 (never used)"), ("2016-01-01", "2026-12-18", "2016-26")):
    print(t)
    for n in (0, 200, 100, 300):
        e, on = switch(g, n)
        e = e[max(pd.Timestamp(a or "2000"), g.index[300]):b]
        print(f"  {'always gold' if not n else f'above {n}-day':14s}", line(e), f"| in gold {on[e.index].mean():.0%}, switches {int(on[e.index].ne(on[e.index].shift()).sum()) - 1}")
D = load(sys.argv[2])
c = pd.Series(D["gold"][:, 1], index=D["days"])
print("our system with it")
for n in (0, 200, 100, 300):
    on = None if not n else (c > c.rolling(n).mean()).values
    for gaps, k in ((True, "D"), (False, "B")):
        s = stats(run(D, gold_on=on, idle_rate=.06, gaps=gaps))
        print(f"  {k} {'always gold' if not n else f'above {n}-day':14s}", {x: round(float(v), 1) for x, v in s.items()})
print("now: GOLDBEES", round(c.iloc[-1], 2), "200-day", round(c.rolling(200).mean().iloc[-1], 2), "| from its high", f"{c.iloc[-1] / c.max() - 1:.1%}")
