"""How the money is used: borrowing, futures on top, hedging, Bitcoin, shorting. Plan: data/tune/better-system/PLAN13.md.
usage: python more_money.py LIVE.pkl PARTS.npz MKTDIR"""
import sys

import less_traded as L
import numpy as np
import pandas as pd
from checkdata import need
from trade import cagr, run

A, B = "2016-01-01", "2026-12-23"


def setup(live, parts, mkt):
    L.init(live, parts)
    D = L.G["D"]
    share = []
    e = run(D, start=A, end=B, shut_buy=L.G["up"], shut_sell=L.G["down"], share=share)
    X = dict(D=D, eq=e, idx=e.index, core=e.pct_change().fillna(e.iloc[0] - 1), share=pd.Series(share, e.index), mkt=mkt)
    X["up"] = pd.Series(D["up"], D["days"]).reindex(e.index)
    X["fx"] = pd.read_parquet(f"{mkt}/INRX.parquet").close.drop(pd.Timestamp("2023-11-02"))           # Yahoo's rate for that day is wrong (85.19 between 83.28 and 83.25)
    X["n50"] = pd.read_parquet("data/prices/NSE_NIFTY50-INDEX.parquet")[["open", "close"]].astype(float)
    X["n50"].index = pd.to_datetime(X["n50"].index)
    check(X)
    return X


def check(X):
    """Stops the test if any series it uses has a gap or a wrong day."""
    from canslim.momgold import GOLD_FILE
    f = lambda p: (lambda x: x.set_axis(pd.to_datetime(x.index)))(pd.read_parquet(p).close.astype(float))
    m = lambda n: pd.read_parquet(f"{X['mkt']}/{n}.parquet").close
    D, days = X["D"], X["D"]["days"]
    n5, app = pd.Series(D["n5"], days), f("data/prices/NSE_NIFTY500-INDEX.parquet")
    btc = m("BTC-USD")
    need(**{"Nifty 500": (n5, days, dict(other=app)), "Nifty 50": (X["n50"].close, days, dict(other=m("NSEI"))),
            "gold fund": (pd.Series(np.where(D["traded"][:, D["syms"].index("GOLDBEES")], D["gold"][:, 1], np.nan), days), days, dict(other=[f(GOLD_FILE), pd.Series(D["C"][:, D["syms"].index("SETFGOLD")], days)])),
            "Bitcoin": (btc, None, dict(hole=1, spike=.15, other=m("BTC-BINANCE"))), "rupee per dollar": (X["fx"], None, {}), "Nasdaq fund": (m("QQQ"), None, dict(spike=.05))})
    print("data check: Nifty 500, Nifty 50, gold, Bitcoin, rupee and Nasdaq are complete, no wrong days")


def rupee(X, name, lag=1):
    """Rupee close of a foreign market on NSE days. lag=1: the last close known before the NSE day (US and crypto closes come after 15:30)."""
    s = pd.read_parquet(f"{X['mkt']}/{name}.parquet")
    s = s.adj if name == "QQQ" else s.close
    p = (s * X["fx"].reindex(s.index.union(X["fx"].index)).ffill().reindex(s.index)).dropna()
    p.index = p.index + pd.Timedelta(days=lag)
    return p.reindex(p.index.union(X["idx"])).ffill().reindex(X["idx"])


def gold(X, cost=.0005, carry=.07):
    g = pd.Series(X["D"]["gold"][:, 1], X["D"]["days"]).reindex(X["idx"]).ffill()
    return g.pct_change().fillna(0) - carry / 250


def nifty(X):
    d = X["n50"].reindex(X["idx"])
    c = d.close.ffill()
    return d.open.fillna(c), c


def hedge(X, h, cost=.0005, carry=.04):
    """Return on the whole portfolio from the short: decided at the close, traded at the next open, sized to the stocks held."""
    o, c = nifty(X)
    want = (h * X["share"] * (~X["up"].astype(bool))).shift(1).fillna(0)                   # size for today, from yesterday's close
    old = want.shift(1).fillna(0)
    gap, day = (o / c.shift(1) - 1).fillna(0), (c / o - 1).fillna(0)
    return -(old * gap + want * day) + want * carry / 250 - (want - old).abs() * cost


def bitcoin(X, n=100, cost=.005, haircut=1.0, binance=False):
    p = pd.read_parquet(f"{X['mkt']}/BTC-USD.parquet")
    if binance:                                                                             # second source from 17 Aug 2017
        b = pd.read_parquet(f"{X['mkt']}/BTC-BINANCE.parquet").close
        p = pd.DataFrame({"close": pd.concat([p.close[:"2017-08-16"], b])})
    c = (p.close * X["fx"].reindex(p.index.union(X["fx"].index)).ffill().reindex(p.index)).dropna()
    r = c.pct_change().fillna(0)
    if haircut != 1:
        r = r - (1 - haircut) * r.mean()                                                    # same swings, only part of the average gain
        c = (1 + r).cumprod()
    on = (c > c.rolling(n).mean()).astype(float) if n else pd.Series(1.0, c.index)
    pos = on.shift(1).fillna(0)                                                             # close decides, held from the next day's open (= that close, it trades round the clock)
    w = (1 + pos * r - (pos - pos.shift(1).fillna(0)).abs() * cost).cumprod()
    w.index = w.index + pd.Timedelta(days=1)                                                # the daily close is 05:30 next morning in India
    return w.reindex(w.index.union(X["idx"])).ffill().reindex(X["idx"]).pct_change().fillna(0)


def weakest(X, k=10, top=150, cost=.001, carry=.04):
    """Return of a short in the k weakest of the most traded stocks, equal parts, chosen at each month's last close, traded at the next open."""
    D = X["D"]
    days, C, O = D["days"], pd.DataFrame(D["C"]).ffill().values, D["O"]
    med = L.G["P"]["med"]
    a = days.searchsorted(X["idx"][0])
    out, held, w = np.zeros(len(days)), np.array([], int), None
    for i in range(a, len(days)):
        if i > a and days[i].month != days[i - 1].month:                                   # yesterday was the month's last day
            j = i - 1
            liq = np.where(L.G["P"]["base"][j] & D["traded"][j - 5:j + 1].any(0), med[j], np.nan)
            pool = np.argsort(-np.nan_to_num(liq, nan=-1))[:top]
            mom = C[j - 21, pool] / C[j - 252, pool] - 1
            new = pool[np.argsort(np.where(np.isfinite(mom), mom, 9))[:k]]
            o = np.where(O[i] > 0, O[i], C[i - 1])
            if len(held):
                out[i] += -(w * (o[held] / C[i - 1, held] - 1)).sum()
            old = dict(zip(held, w)) if len(held) else {}
            turn = sum(abs(1 / k - old.get(s, 0)) for s in new) + sum(v for s, v in old.items() if s not in set(new))
            held, w = new, np.full(k, 1 / k)
            r = C[i, held] / o[held] - 1
            out[i] += -(w * r).sum() - turn * cost
        elif len(held):
            r = np.nan_to_num(C[i, held] / C[i - 1, held] - 1)
            out[i] = -(w * r).sum()
        if len(held):
            out[i] += w.sum() * carry / 250
            w = w * (1 + r) / (1 + out[i])
    return pd.Series(out, days).reindex(X["idx"])


def mix(X, parts, on_top=(), loan=.12, cost=.003, start=None):
    """parts: [(weight, daily returns)], reset on each month's first day; weights above 1 in all are borrowed. on_top: [(weight, returns)] futures, reset daily."""
    idx = X["idx"] if start is None else X["idx"][X["idx"] >= start]
    R = [(w, r.reindex(idx).values) for w, r in parts]
    T = sum(w * r.reindex(idx).values for w, r in on_top) if on_top else np.zeros(len(idx))
    v, e, out, low = None, 1.0, [], 9.0
    for i, d in enumerate(idx):
        if v is None or d.month != idx[i - 1].month:
            new = np.array([w * e for w, _ in R])
            if v is not None and len(R) + (new.sum() > e * 1.0001) > 1:
                e -= np.abs(new - v).sum() * cost
            v, debt = np.array([w * e for w, _ in R]), sum(w for w, _ in R) * e - e
        prev = e
        v = v * (1 + np.array([r[i] for _, r in R]))
        debt = debt * (1 + loan / 250) if debt > 0 else debt
        gain = prev * T[i]
        debt -= gain
        e = v.sum() - debt
        low = min(low, e / v.sum())
        out.append(e)
    s = pd.Series(out, idx)
    s.attrs["low"] = low
    return s


def row(e):
    dd = lambda x: (x / x.cummax() - 1).min() * 100
    a, b = e[:"2022"], e["2023":]
    r = e.pct_change().dropna()
    return {"a year": cagr(e), "worst": dd(e), "16-22": cagr(a), "worst 16-22": dd(a), "23-26": cagr(b), "worst 23-26": dd(b), "2026": (e.iloc[-1] / e[:"2025"].iloc[-1] - 1) * 100,
            "sharpe": (r.mean() * 250 - .06) / (r.std() * 250 ** .5), "Rs 10 lakh": e.iloc[-1] * 10, "own money low": e.attrs.get("low", 1)}


if __name__ == "__main__":
    X = setup(*sys.argv[1:4])
    d = X["core"]
    S = {"gold futures": gold(X), "short Nifty h=1": hedge(X, 1), "Bitcoin above 100-day": bitcoin(X), "Bitcoin always": bitcoin(X, 0), "short 10 weakest": weakest(X)}
    print("the pieces alone: a year, worst fall, how they move with D (monthly)")
    m = lambda r: (1 + r).resample("ME").prod() - 1
    for n, r in S.items():
        e = (1 + r).cumprod()
        print(f"  {n:24} {cagr(e):6.1f} {(e / e.cummax() - 1).min() * 100:7.1f}   {m(r).corr(m(d)):+.2f}   16-22 {cagr(e[:'2022']):.1f}, 23-26 {cagr(e['2023':]):.1f}")
    J = {"D today": mix(X, [(1, d)])}
    for k in (1.25, 1.5, 2):
        J[f"L borrow {k}x"] = mix(X, [(k, d)])
    for k in (.3, .5):
        J[f"G gold futures +{k:.0%}"] = mix(X, [(1, d)], [(k, S["gold futures"])])
    for k in (.5, 1):
        J[f"H short Nifty {k:.0%}"] = mix(X, [(1, d)], [(1, hedge(X, k))])
    for k in (.1, .2):
        J[f"B Bitcoin {k:.0%}"] = mix(X, [(1 - k, d), (k, S["Bitcoin above 100-day"])])
    for n in (50, 200, 0):
        J[f"  B 20%, {n or 'no'} day rule"] = mix(X, [(.8, d), (.2, bitcoin(X, n))])
    for k in (.3, .5):
        J[f"W short weakest +{k:.0%}"] = mix(X, [(1, d)], [(k, S["short 10 weakest"])])
    q = rupee(X, "QQQ").pct_change().fillna(0)
    D2 = {**X["D"]}
    g0 = pd.DataFrame(D2["gold"], D2["days"], columns=["o", "c"]).ffill()
    qq = (1 + q.reindex(D2["days"]).fillna(0)).cumprod()
    half = (.5 * g0.c.pct_change().fillna(0) + .5 * qq.pct_change().fillna(0) + 1).cumprod()
    D2["gold"] = np.c_[half * (1 + .5 * (g0.o / g0.c - 1)), half]
    e = run(D2, start=A, end=B, shut_buy=L.G["up"], shut_sell=L.G["down"])
    J["N spare cash gold + Nasdaq"] = e
    T = pd.DataFrame({k: row(v) for k, v in J.items()}).T
    print("\n" + T.round(2).to_string(float_format=lambda v: f"{v:.1f}"))
    T.to_csv("data/tune/better-system/more_money.csv")
