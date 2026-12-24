"""Rotating between whole systems, or holding several at once (PLAN15, R5). usage: python rotation_systems.py LIVE.pkl PARTS.npz MKTDIR"""
import contextlib
import io

import numpy as np
import pandas as pd

with contextlib.redirect_stdout(io.StringIO()):
    from rotation import A, B, D, L, X, dd, idx, line, rotate, run
from canslim import goldslice, newmix
from canslim.cashfund import Fund

key = [f"{d:%Y-%m-%d}" for d in idx]
sim = lambda gold, gaps: run(D, gold=gold, gaps=gaps, start=A, end=B, shut_buy=L.G["up"], shut_sell=L.G["down"])
ours, d_ = sim(False, False), X["eq"]
g = pd.DataFrame(D["gold"], D["days"], columns=["fill", "close"]).ffill().dropna()
dk = pd.Series(d_.values, key)
slice_ = pd.Series([e["equity"] for e in goldslice.simulate(dk, Fund(g))["eq"]], idx)
p = pd.read_parquet(f"{X['mkt']}/BTC-USD.parquet").close
btc = (p * X["fx"].reindex(p.index.union(X["fx"].index)).ffill().reindex(p.index)).dropna()
mix = pd.Series([e["equity"] for e in newmix.simulate(dk, btc, g.close)["eq"]], idx)
S = pd.DataFrame({"our system": ours, "picks+gaps+gold": d_, "80/20 gold": slice_, "new mix": mix})
R = S.pct_change().fillna(0)
M = (1 + R).resample("ME").prod() - 1
print("best system of the month, share of months:", (M.idxmax(axis=1).value_counts(normalize=True) * 100).round(0).astype(int).to_dict())
for n in (1, 3, 6):
    lead = (1 + M).rolling(n).apply(np.prod, raw=True).shift(1).dropna().idxmax(axis=1)
    nxt = pd.Series([M.at[d, lead[d]] for d in lead.index], lead.index)
    print(f"  leader of the last {n} months: next month {nxt.mean() * 100:+.2f}%, average of all four {M.loc[lead.index].mean(axis=1).mean() * 100:+.2f}% | 2023-26: {nxt['2023':].mean() * 100:+.2f}% against {M['2023':].mean(axis=1).mean() * 100:+.2f}%")
from rotation import COST
for c in S:
    COST[c] = .003
    line(c, S[c])
V = (1 + R).cumprod()
line("a quarter in each, reset monthly", rotate("equal", 1, S.columns, R=R, val=V)[0])
two = ["our system", "new mix"]
line("half our system, half new mix", rotate("equal", 1, two, R=R, val=V)[0])
for rule in ("R1", "R2", "R3"):
    for n in (1, 3, 6):
        line(f"{rule}, last {n} months, between systems", rotate(rule, n, S.columns, R=R, val=V)[0])
