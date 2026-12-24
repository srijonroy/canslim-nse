"""Backtest of the live code (canslim/newmix.simulate) on the checked data. usage: python newmix_backtest.py LIVE.pkl PARTS.npz MKTDIR"""
import sys

import numpy as np
import pandas as pd
from more_money import cagr, setup

from canslim import newmix as N

X = setup(*sys.argv[1:4])
e = X["eq"].copy()
S = pd.Series(e.values, [f"{d:%Y-%m-%d}" for d in e.index])
p = pd.read_parquet(f"{X['mkt']}/BTC-USD.parquet").close
btc = (p * X["fx"].reindex(p.index.union(X["fx"].index)).ffill().reindex(p.index)).dropna()
gold = pd.Series(X["D"]["gold"][:, 1], X["D"]["days"]).ffill().dropna()
dd = lambda s: (s / s.cummax() - 1).min() * 100


def show(name, r):
    E = pd.DataFrame(r["eq"])
    v = E.set_index(pd.to_datetime(E.date)).equity
    y = v.resample("YE").last()
    print(f"{name:34} {cagr(v):.1f} a year, worst fall {dd(v):.1f} | 16-22 {cagr(v[:'2022']):.1f}, 23-26 {cagr(v['2023':]):.1f} | Rs 10 lakh -> {v.iloc[-1] / 1e5:.0f} lakh | 2026 {(v.iloc[-1] / v[:'2025'].iloc[-1] - 1) * 100:+.1f}%"
          f" | lowest margin / gold position {(E.margin / E.gold_fut).min():.1%} | extra margin refills {sum(m[1] == 'margin refilled: stocks' for m in r['moves'])} | Bitcoin trades {sum('Bitcoin' in m[1] for m in r['moves'])}")
    return v


a = show("live rules", N.simulate(S, btc, gold))
print("  by year", (pd.concat([pd.Series([1e6], [pd.Timestamp('2015-12-31')]), a.resample('YE').last()]).pct_change().dropna() * 100).round(0).astype(int).tolist())
show("Bitcoin costs doubled", N.simulate(S, btc, gold, btc_cost=.01))
r = btc.pct_change().fillna(0)
show("Bitcoin gains a quarter", N.simulate(S, (1 + r - .75 * r["2016":].mean()).cumprod(), gold))
g = gold.pct_change().fillna(0)
flat = (1 + g - g["2016":].mean() + .07 / 250).cumprod()
show("gold futures only earn their cost", N.simulate(S, btc, flat))
show("both", N.simulate(S, (1 + r - .75 * r["2016":].mean()).cumprod(), flat))
print(f"{'stock system alone':34} {cagr(e):.1f} a year, worst fall {dd(e):.1f}")
