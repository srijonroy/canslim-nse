"""Does following the money pay? Plan: data/tune/better-system/PLAN15.md. usage: python rotation.py LIVE.pkl PARTS.npz MKTDIR"""
import sys

import less_traded as L
import numpy as np
import pandas as pd
from more_money import A, B, bitcoin, gold, rupee, setup
from trade import cagr, run

X = setup(*sys.argv[1:4])
idx, D = X["idx"], X["D"]
S = run(D, gold=False, gaps=True, start=A, end=B, shut_buy=L.G["up"], shut_sell=L.G["down"])
g = pd.Series(D["gold"][:, 1], D["days"]).ffill()
btc = bitcoin(X, 0, cost=0)
P = pd.DataFrame({"stocks": S.pct_change().fillna(0), "gold": g.pct_change().reindex(idx).fillna(0), "Bitcoin": btc, "Nasdaq": rupee(X, "QQQ").pct_change().fillna(0)})
early = pd.DataFrame({"gold": g, "Bitcoin": rupee({**X, "idx": D["days"]}, "BTC-USD"), "Nasdaq": rupee({**X, "idx": D["days"]}, "QQQ")})[:"2015"].pct_change().fillna(0)      # a year before, for the look-back
s0 = run(D, gold=False, gaps=True, start="2015-01-01", end="2015-12-31", shut_buy=L.G["up"], shut_sell=L.G["down"]).pct_change().fillna(0)
early["stocks"] = s0.reindex(early.index).fillna(0)
ALL = pd.concat([early["2015":][P.columns], P])
V = (1 + ALL).cumprod()
COST = pd.Series({"stocks": .003, "gold": .001, "Bitcoin": .005, "Nasdaq": .01, "a": .003, "b": .003, "c": .003})
dd = lambda e: (e / e.cummax() - 1).min() * 100


def rotate(rule, months, cols=("stocks", "gold", "Bitcoin", "Nasdaq"), late=1, mult=1.0, R=ALL, val=V):
    cols = list(cols)
    r, v, days = R[cols].values, val[cols].values, R.index
    cost = COST.reindex(cols).values * mult
    a, w, e, out, picks = days.searchsorted(idx[0]), np.zeros(len(cols)), 1.0, [], []
    due = None
    for i in range(a, len(days)):
        if i == a or days[i].month != days[i - 1].month:
            due = i + late - 1
        if i == due:
            j = i - 1 - (late > 0)
            m = v[j] / v[max(j - 21 * months, 0)] - 1
            o = np.argsort(-m)
            new = np.zeros(len(cols))
            if rule == "R1":
                new[o[0]] = 1
            elif rule == "R2":
                new[o[:2]] = .5
            elif rule == "R3":
                new[o] = np.array([.4, .3, .2, .1])[:len(cols)] / sum([.4, .3, .2, .1][:len(cols)])
            elif rule == "R4":
                new[m > 0] = 1 / len(cols)
            else:
                new[:] = 1 / len(cols)
            if rule in ("R1", "R2"):
                new[m <= 0] = 0
            e *= 1 - (np.abs(new - w) * cost).sum()
            w = new
            picks.append(new)
        k = 1 + (w * r[i]).sum() + (1 - w.sum()) * .05 / 250
        w = w * (1 + r[i]) / k
        e *= k
        out.append(e)
    return pd.Series(out, days[a:]), np.array(picks)


def line(n, e):
    a, b = e[:"2022"], e["2023":]
    print(f"{n:42} {cagr(e):6.1f} {dd(e):7.1f} | 16-22 {cagr(a):6.1f} {dd(a):6.1f} | 23-26 {cagr(b):6.1f} {dd(b):6.1f} | 2026 {(e.iloc[-1] / e[:'2025'].iloc[-1] - 1) * 100:+6.1f}")


M = (1 + P).resample("ME").prod() - 1
print("the observation: share of months in which each piece was the best:", (M.idxmax(axis=1).value_counts(normalize=True) * 100).round(0).astype(int).to_dict())
print("how they move together (monthly):", {f"{a}-{b}": round(M[a].corr(M[b]), 2) for k, a in enumerate(M) for b in list(M)[k + 1:]})
MA = (1 + ALL).resample("ME").prod() - 1
for n in (1, 3, 6, 12):
    past = (1 + MA).rolling(n).apply(np.prod, raw=True).shift(1).loc[M.index]
    lead = past.idxmax(axis=1)
    nxt = pd.Series([M.at[d, lead[d]] for d in M.index], M.index)
    other = pd.Series([M.loc[d].drop(lead[d]).mean() for d in M.index], M.index)
    x = nxt - other
    print(f"  leader of the last {n:2} months: next month {nxt.mean() * 100:+.1f}%, the other three {other.mean() * 100:+.1f}%, leads again {(M.idxmax(axis=1) == lead).mean():.0%} of months (chance 25%) | 16-22 {x[:'2022'].mean() * 100:+.1f}, 23-26 {x['2023':].mean() * 100:+.1f} points, t {x.mean() / x.std() * len(x) ** .5:.1f}")
print(f"\n{'':42} a year   worst")
line("D: picks + gap-ups + gold", X["eq"])
line("stocks part without gold", S)
eqw, _ = rotate("equal", 1)
line("fixed equal parts of the four", eqw)
line("fixed equal parts, no Bitcoin", rotate("equal", 1, ("stocks", "gold", "Nasdaq"))[0])
for rule in ("R1", "R2", "R3", "R4"):
    for n in (1, 3, 6, 12):
        line(f"{rule}, last {n} months", rotate(rule, n)[0])
print("\nwithout Bitcoin")
for rule in ("R1", "R2", "R3", "R4"):
    for n in (3, 6, 12):
        line(f"{rule}, last {n} months, no Bitcoin", rotate(rule, n, ("stocks", "gold", "Nasdaq"))[0])
