"""PLAN19 follow-up: a basket of companies where only the ROE rule fails, held 6 months. usage: python -m canslim.studies.grid.laurus_basket WORKDIR ROE.npy main | random PART"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from canslim.studies.grid import engine as E

COST, PARTS = .003, 6


def basket(pick, O, C, gold, up, first, cost=COST, drop=()):
    """pick[i]: stocks chosen at the close of day i. Daily value of 1 rupee; also the trades (stock, day in, day out, return)."""
    n, (go, gc) = len(C), gold
    parts = [dict(H={}, g=1 / PARTS / gc[0]) for _ in range(PARTS)]
    v, trades, k, todo = np.empty(n), [], 0, None
    for i in range(n):
        if todo is not None:
            p, stocks = todo
            t = go[i] if go[i] == go[i] else gc[i]
            price = lambda s: O[i, s] if O[i, s] == O[i, s] else C[i, s]
            worth = p["g"] * t
            for s, (sh, d0, e) in p["H"].items():
                worth += sh * price(s) * (1 - cost)
                trades.append((s, d0, i, price(s) / e * (1 - cost) ** 2 - 1))
            each = min(1 / len(stocks), .2) * worth if stocks else 0.0
            p["H"] = {s: (each * (1 - cost) / price(s), i, price(s)) for s in stocks}
            p["g"], todo = (worth - each * len(stocks)) / t, None
        v[i] = sum(p["g"] * gc[i] + sum(h[0] * C[i, s] for s, h in p["H"].items()) for p in parts)
        if first[i] and i + 1 < n:
            todo = (parts[k % PARTS], [s for s in pick[i] if s not in drop] if up[i] else [])
            k += 1
    return v, trades


if __name__ == "__main__":
    w = Path(sys.argv[1])
    E.init(w)
    idx, syms = E.W["idx"], E.W["syms"]
    T, Y = np.load(sys.argv[2])
    a = lambda n: np.asarray(E.arr(n))
    b = a("M_base")
    price = a("M_trend") & a("M_prox_high>=0.85") & a("M_rs>=0.8") & b
    rest, cagr, roe = a("M_np_yoy>=25") & a("M_sales>=20") & a("M_npm_up"), a("M_ttm_cagr3>=15"), a("M_roe>=20")
    O, C = np.load(w / "X_O.npy"), np.load(w / "X_C.npy")
    gold = E.W["fund"]["gold"]
    gold = (np.array(gold[0], float), pd.Series(np.array(gold[1], float)).ffill().bfill().values)
    up, first = E.W["mk"][1], np.r_[True, idx.month[1:] != idx.month[:-1]]
    L = lambda m: [np.flatnonzero(x).tolist() for x in m]
    cg = lambda s: ((s.iloc[-1] / s.iloc[0]) ** (365.25 / (s.index[-1] - s.index[0]).days) - 1) * 100
    show = lambda v: (lambda s: f"{cg(s):5.1f} a year, worst fall {(s / s.cummax() - 1).min() * 100:.1f} | 16-22 {cg(s[:'2022']):.1f}, 23-26 {cg(s['2023':]):.1f}, 2026 {(s.iloc[-1] / s[:'2025'].iloc[-1] - 1) * 100:+.1f}")(pd.Series(v, idx))
    mB = price & rest & cagr & ~roe
    if sys.argv[3] == "main":
        for n, m in (("B Laurus type", mB), ("A our list", price & rest & cagr & roe), ("D Wockhardt type", price & ~a("M_np_yoy>=25") & (Y < .1)), ("E any, price rules", price)):
            v, t = basket(L(m), O, C, gold, up, first)
            print(f"{n:20} {show(v)} | buys {len(t)}, at a profit {np.mean([x[3] > 0 for x in t]):.0%}, average {np.mean([x[3] for x in t]):+.1%}, middle {np.median([x[3] for x in t]):+.1%}")
            if n[0] == "B":
                vb, tb = v, t
        print(f"{'B at double costs':20} {show(basket(L(mB), O, C, gold, up, first, cost=.006)[0])}")
        by = pd.Series([x[3] for x in tb], [x[0] for x in tb]).groupby(level=0).sum().sort_values(ascending=False)
        print(f"{'B without its 5 best':20} {show(basket(L(mB), O, C, gold, up, first, drop=set(by.index[:5]))[0])} | {[syms[s] for s in by.index[:5]]}")
        s = pd.Series(vb, idx)
        print("B by year", (pd.concat([pd.Series([1.0], [pd.Timestamp('2015-12-31')]), s.resample('YE').last()]).pct_change().dropna() * 100).round(0).astype(int).tolist())
        n5 = pd.read_parquet("data/prices/NSE_NIFTY500-INDEX.parquet")["close"]
        n5.index = pd.to_datetime(n5.index)
        print(f"{'Nifty 500':20} {show(n5.sort_index().reindex(idx).ffill().values)}\n{'gold':20} {show(gold[1])}")
        print("first of a month, up:", f"{np.mean([up[i] for i in np.flatnonzero(first)]):.0%}", "| companies of type B on those days, middle", int(np.median([mB[i].sum() for i in np.flatnonzero(first) if up[i]])))
        print("Laurus bought:", [(str(idx[x[1]].date()), f"{x[3]:+.0%}") for x in tb if syms[x[0]] == "LAURUSLABS"], "| Wockhardt bought:", [(str(idx[x[1]].date()), f"{x[3]:+.0%}") for x in tb if syms[x[0]] == "WOCKPHARMA"])
        i = len(idx) - 1
        print("type B on", idx[i].date(), sorted(syms[j] for j in np.flatnonzero(mB[i])))
    else:
        rng, out = np.random.default_rng(int(sys.argv[4])), []
        E_ = [np.flatnonzero(x) for x in price]
        for _ in range(25):
            P = [rng.choice(E_[i], min(int(mB[i].sum()), len(E_[i])), replace=False).tolist() if first[i] and mB[i].any() else [] for i in range(len(idx))]
            out.append(cg(pd.Series(basket(P, O, C, gold, up, first)[0], idx)))
        print(" ".join(f"{x:.2f}" for x in out))
