"""PLAN16 follow-up: strong results gap-ups first. usage: python strong_gaps.py LIVE.pkl PARTS.npz MKTDIR"""
import sys

import less_traded as L
import numpy as np
import pandas as pd
from more_money import A, B, cagr, setup
from trade import run

X = setup(*sys.argv[1:4])
D = X["D"]
rk = np.nan_to_num(pd.DataFrame(np.where(D["liq"], L.G["P"]["rs"], np.nan)).rank(axis=1, pct=True).values)
strong = lambda i, j: rk[i - 1, j] >= .8
dd = lambda e: (e / e.cummax() - 1).min() * 100
for n, s in (("D today", None), ("F1 strong gap-ups before the list", (strong, None)), ("F2 and make room for them", (strong, "room"))):
    bk = []
    e = run(D, start=A, end=B, shut_buy=L.G["up"], shut_sell=L.G["down"], strong_first=s, book=bk)
    g = sum(1 for b in bk if b[1] and strong(b[2] - 1, b[0]))
    print(f"{n:36} {cagr(e):.1f} a year, worst fall {dd(e):.1f} | 16-22 {cagr(e[:'2022']):.1f}, 23-26 {cagr(e['2023':]):.1f} | 2026 {(e.iloc[-1] / e[:'2025'].iloc[-1] - 1) * 100:+.1f} | trades {len(bk)}, strong gap-ups bought {g}")
