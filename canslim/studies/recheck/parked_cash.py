"""Where should money wait: nothing, liquid fund, government bonds or gold? usage: python parked_cash.py LIVE.pkl PARTS.npz MKTDIR"""
import sys

import less_traded as L
import numpy as np
import pandas as pd
from more_money import A, B, bitcoin, gold, mix, row, setup
from trade import cagr, run


X = setup(*sys.argv[1:4])
idx, D = X["idx"], X["D"]
FEE = {"liquid fund": .002, "10-year govt bonds": .002}                                    # a year


def fund(name, fee):
    s = pd.read_parquet(f"data/indices/{name}.parquet").close.astype(float).sort_index()
    s = s[~s.index.duplicated()]
    odd = ((s / s.shift() - 1).abs() > .009) & ((s / s.shift(-1) - 1).abs() > .009) & ((s / s.shift() - 1) * (s / s.shift(-1) - 1) > 0)
    s = s[~odd]                                                                           # single wrong days (4 Jun, 4 Oct, 4 Nov 2023)
    hole = s.index[s.index.to_series().diff().dt.days > 30]                               # the file lacks years before 23 Jun 2016 (overnight) and 9 Nov 2015 (bonds)
    if len(hole):
        s = s[hole[-1]:]
    r = s.reindex(s.index.union(D["days"])).ffill().reindex(D["days"]).pct_change().fillna(0) - fee / 250
    r[r.index <= s.index[0]] = .062 / 250                                                 # before the file starts: overnight money paid about 6.4%
    r[r.index > s.index[-1]] = .05 / 250                                                  # days after the file ends
    w = s[max(s.index[0], pd.Timestamp(A)):]
    g = w.index.to_series().diff().dt.days
    big = w.pct_change()
    big = big[big.abs() > (.002 if "1D" in name else .015)]
    if "1D" not in name:                                                                  # a big day is real if another bond index moved the same way (within 1 point)
        o = pd.read_parquet("data/indices/NIFTY COMPOSITE G-SEC INDEX.parquet").close.astype(float).pct_change()
        big = big[[not abs(o.get(d, 9) - v) < .01 for d, v in big.items()]]
    miss = D["days"][(D["days"] >= w.index[0]) & (D["days"] <= w.index[-1])].difference(w.index)
    if g.max() > 7 or len(big):
        raise SystemExit(f"DATA NOT CLEAN, test not run: {name}, longest hole {g.max()} days, unexplained days {dict(big)}")
    print(f"data check: {name} clean from {w.index[0].date()} to {w.index[-1].date()}; {len(miss)} single days missing, none longer than {int(g.max())} calendar days (the return lands on the next day)")
    return r, s.index[0].date(), s.index[-1].date()


F = {}
for n, f in (("liquid fund", "NIFTY 1D RATE INDEX"), ("10-year govt bonds", "NIFTY 10 YR BENCHMARK G-SEC")):
    F[n], a, b = fund(f, FEE[n])
    e = (1 + F[n].loc[A:B]).cumprod()
    print(f"{n}: {f}, {a} to {b} | {cagr(e):.1f}% a year, worst fall {(e / e.cummax() - 1).min() * 100:.1f}% | 2026 {(e.iloc[-1] / e[:'2025'].iloc[-1] - 1) * 100:+.1f}%")
g = pd.Series(D["gold"][:, 1], D["days"]).ffill().pct_change().fillna(0)
F["gold"] = g
go = lambda gaps, park: run({**D, "gold": np.c_[(1 + park).cumprod(), (1 + park).cumprod()]} if park is not None else D, gold=park is not None, gaps=gaps, start=A, end=B, shut_buy=L.G["up"], shut_sell=L.G["down"], gcost=.0005)
J = {}
for t, gaps in (("our system", False), ("picks + gap-ups", True)):
    for n in ("nothing", "liquid fund", "10-year govt bonds"):
        J[f"{t}, spare money in {n}"] = go(gaps, F.get(n))
    J[f"{t}, spare money in gold"] = run(D, gold=True, gaps=gaps, start=A, end=B, shut_buy=L.G["up"], shut_sell=L.G["down"])
b0 = bitcoin(X)
p = pd.read_parquet(f"{X['mkt']}/BTC-USD.parquet").close
q = (p * X["fx"].reindex(p.index.union(X["fx"].index)).ffill().reindex(p.index)).dropna()
on = (q > q.rolling(100).mean()).astype(float).shift(1).fillna(0)
on.index = on.index + pd.Timedelta(days=1)
off = 1 - on.reindex(on.index.union(idx)).ffill().reindex(idx).fillna(0)
late = off * off.shift(1).fillna(0)                                                       # the fund starts earning a day after Bitcoin is sold
liquid = F["liquid fund"].reindex(idx)
for n in ("nothing", "liquid fund", "10-year govt bonds", "gold"):
    r = b0 if n == "nothing" else b0 + late * F[n].reindex(idx) - (off - off.shift(1).fillna(0)).abs() * .0005
    J[f"new mix, Bitcoin part waits in {n}"] = mix(X, [(.7, X["core"]), (.2, r), (.1, liquid)], [(.5, gold(X))])
r = b0 + late * liquid - (off - off.shift(1).fillna(0)).abs() * .0005
J["new mix, all spare money in liquid fund"] = mix(X, [(.7, J["picks + gap-ups, spare money in liquid fund"].pct_change().fillna(0)), (.2, r), (.1, liquid)], [(.5, gold(X))])
T = pd.DataFrame({k: row(v) for k, v in J.items()}).T.drop(columns=["own money low"])
print(T.to_string(float_format=lambda v: f"{v:.1f}"))
T.to_csv("data/tune/better-system/parked_cash.csv")
print("Bitcoin part waiting:", f"{off.mean():.0%} of days")
