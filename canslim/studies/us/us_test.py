"""US stocks. Plan and pass marks: data/tune/better-system/PLAN14.md. usage: python -m canslim.studies.us.us_test WORKDIR"""
import pickle
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "canslim/studies/recheck")
import more_money as M  # noqa: E402
from trade import cagr, run  # noqa: E402

A, B = "2017-01-03", "2026-12-10"
dd = lambda e: (e / e.cummax() - 1).min() * 100


def momentum(D, k=20, top=500, rule=True, cost=.0015, late=0, drop=(), pick=None):
    """k strongest of the `top` most traded, chosen at a month's last close, bought at the next open, equal parts."""
    days, C, O = D["days"], pd.DataFrame(D["C"]).ffill().values, D["O"]
    sma = pd.Series(D["sp"]).rolling(200).mean().values
    a, b = days.searchsorted(pd.Timestamp(A)), days.searchsorted(pd.Timestamp(B), side="right")
    v, held, out = 1.0, {}, []
    for i in range(a, b):
        j = i - 1 - late
        if i == a or days[i - late].month != days[j].month:
            pool = np.flatnonzero(D["liq"][j])
            pool = pool[np.argsort(-D["med"][j, pool])][:top]
            mom = C[j - 21, pool] / C[j - 252, pool] - 1 if j >= 252 else np.full(len(pool), np.nan)
            pool = np.array([s for s in pool[np.argsort(-np.nan_to_num(mom, nan=-9))] if s not in drop])[:k]
            if pick is not None:
                pool = pick(j, k)
            if rule and not D["sp"][j] > sma[j]:
                pool = np.array([], int)
            o = np.where(np.isfinite(O[i]) & (O[i] > 0), O[i], C[i - 1])
            v = v + sum(n * (o[s] - C[i - 1, s]) for s, n in held.items()) if held else v
            want = {s: v / k / o[s] for s in pool}
            turn = sum(abs(want.get(s, 0) - held.get(s, 0)) * o[s] for s in set(want) | set(held))
            v -= turn * cost
            held = {s: v / k / o[s] for s in pool}
            v += sum(n * (C[i, s] - o[s]) for s, n in held.items())
        else:
            v += sum(n * (C[i, s] - C[i - 1, s]) for s, n in held.items())
        out.append(v)
    return pd.Series(out, days[a:b])


def nasdaq(W, lev=1, n=0, cost=.001, late=0, start="1986-01-02"):
    """Nasdaq-100 fund, lev times a day (borrowing at the T-bill rate + 0.5%, fund fee 0.95% if lev > 1), only while above its n-day average."""
    x = pd.read_parquet(f"{W}/mkt/NDX.parquet")
    c = x.close
    o = x.open.where((x.open > 0) & ((x.open / c.shift(1) - 1).abs() > 1e-6), c)            # no real open in the file (most days before 2000): trade at that day's close
    tb = pd.read_parquet(f"{W}/mkt/IRX.parquet").close.reindex(c.index).ffill().fillna(4) / 100
    fee = ((lev - 1) * (tb + .005) + (.0095 if lev > 1 else .002)) / 252
    on = (c > c.rolling(n).mean()).astype(float) if n else pd.Series(1.0, c.index)
    p = on.shift(1 + late).fillna(0)
    was = p.shift(1).fillna(0)
    gap, day = (o / c.shift(1) - 1).fillna(0), (c / o - 1).fillna(0)
    r = np.where((p > 0) & (was > 0), lev * ((1 + gap) * (1 + day) - 1) - fee, np.where(p > 0, lev * day - fee - cost, np.where(was > 0, lev * gap - cost, 0)))
    return (1 + pd.Series(r, c.index)[start:B]).cumprod()


def rupees(e, X):
    """A dollar series on Indian days: last US close known, times the rupee rate."""
    p = (e * X["fx"].reindex(e.index.union(X["fx"].index)).ffill().reindex(e.index)).dropna()
    p.index = p.index + pd.Timedelta(days=1)
    return p.reindex(p.index.union(X["idx"])).ffill().reindex(X["idx"]).dropna()


def row(e):
    e = e[A:B]
    r = e.pct_change().dropna()
    return {"a year": cagr(e), "worst": dd(e), "17-22": cagr(e[:"2022"]), "23-26": cagr(e["2023":]), "2026": (e.iloc[-1] / e[:"2025"].iloc[-1] - 1) * 100, "sharpe": (r.mean() * 250 - .06) / (r.std() * 250 ** .5), "Rs 10 lakh": e.iloc[-1] / e.iloc[0] * 10}


def india_price_only(X, gaps):
    """Our Indian system without its earnings checks: the like-for-like comparison."""
    import less_traded as L
    D, P = X["D"], L.G["P"]
    liq = P["base"] & (np.nan_to_num(P["med"]) >= 3e7) & D["traded"]
    rk = pd.DataFrame(np.where(liq, P["rs"], np.nan)).rank(axis=1, pct=True).values
    ok = liq & P["price"] & (rk >= .8)
    C, O = pd.DataFrame(np.where(D["traded"], D["C"], np.nan)), pd.DataFrame(D["O"])
    pc = C.shift(1)
    J = ((O >= 1.03 * pc) & (C >= 1.07 * pc)).values & (D["vx"] >= 3) & liq
    E = {**D, "passing": [sorted(np.flatnonzero(ok[i]), key=lambda j: -rk[i, j]) for i in range(len(ok))], "gaps": {i: sorted(np.flatnonzero(J[i]), key=lambda j: -np.nan_to_num(rk[i, j], nan=-1)) for i in range(len(J)) if J[i].any()}, "ind": [-1] * len(D["ind"])}
    return run(E, gold=False, gaps=gaps, start=A, end=B, shut_buy=L.G["up"], shut_sell=L.G["down"])


if __name__ == "__main__":
    W = sys.argv[1]
    D = pickle.load(open(f"{W}/us.pkl", "rb"))
    X = M.setup(f"{W}/live7.pkl", f"{W}/parts7.npz", f"{W}/mkt")
    us = lambda gaps, **k: rupees(run(D, gold=False, gaps=gaps, start=A, end=B, cost=.0015, **k), X)
    J = {"U1 our rules, US stocks": us(False), "U2 + gap-ups": us(True)}
    for k in (10, 20, 40):
        J[f"U3 {k} strongest"] = rupees(momentum(D, k), X)
    J["U3 20 strongest, no market rule"] = rupees(momentum(D, 20, rule=False), X)
    J["U4 Nasdaq-100 fund held"] = rupees(nasdaq(W), X)
    for lev, n in ((2, 200), (2, 100), (2, 150), (2, 250), (2, 0), (3, 200)):
        J[f"U5 {lev}x Nasdaq, {f'above {n}-day' if n else 'always'}"] = rupees(nasdaq(W, lev, n), X)
    J["India: our rules without earnings"] = india_price_only(X, False)
    J["India: same + gap-ups"] = india_price_only(X, True)
    e = X["eq"][A:B]
    J["India: D (today's best)"] = e
    print(pd.DataFrame({k: row(v) for k, v in J.items()}).T.to_string(float_format=lambda v: f"{v:.1f}"))
    print("\n2x Nasdaq in dollars on years not looked at before, 1986-2015 (a year / worst fall)")
    for lev, n in ((1, 0), (2, 0), (2, 100), (2, 150), (2, 200), (2, 250), (3, 200)):
        z = nasdaq(W, lev, n)[:"2015"]
        print(f"  {lev}x {n or 'always'}: {cagr(z):.1f} / {dd(z):.0f}   86-99 {cagr(z[:'1999']):.1f}, 00-15 {cagr(z['2000':]):.1f}")
    pickle.dump(J, open(f"{W}/us_series.pkl", "wb"))
