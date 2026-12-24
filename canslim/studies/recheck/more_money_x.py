"""The combination of PLAN13.md and the attempts to break it. usage: python more_money_x.py LIVE.pkl PARTS.npz MKTDIR"""
import sys

import numpy as np
import pandas as pd
from more_money import bitcoin, gold, mix, row, setup
from trade import cagr


def yearly_tax(r, rate):
    """Daily returns after tax on each calendar year's net gain, losses carried forward."""
    out, bank = r.copy(), 0.0
    for y, x in r.groupby(r.index.year):
        g = (1 + x).prod() - 1 + bank
        if g > 0:
            out[x.index[-1]] = (1 + x.iloc[-1]) * (1 - rate * g / (1 + (1 + x).prod() - 1)) - 1
            bank = 0.0
        else:
            bank = g
    return out


def trade_tax(r, rate):
    """Daily returns after tax on every winning trade (a run of days with a position), no set-off."""
    out, on, v = r.copy(), False, 1.0
    for i, x in enumerate(r.values):
        if x != 0:
            v, on = (v if on else 1.0) * (1 + x), True
        nxt = r.values[i + 1:i + 6]
        if on and (len(nxt) == 0 or not nxt.any()):
            if v > 1:
                out.iloc[i] = (1 + x) * (1 - rate * (v - 1) / v) - 1
            on = False
    return out


if __name__ == "__main__":
    X = setup(*sys.argv[1:4])
    d, idx = X["core"], X["idx"]
    cash = pd.Series(.05 / 250, idx)

    def x(k=1.0, core=d, btc=None, au=None, cost=.003, start=None, wb=.2, wg=.5, wc=.1):
        btc, au = bitcoin(X) if btc is None else btc, gold(X) if au is None else au
        return mix(X, [((1 - wb - wc) * k, core), (wb, btc), (wc, cash)], [(wg, au)] if wg else [], cost=cost, start=start)
    base = mix(X, [(1, d)])
    J = {"D today": base, "X": x()}
    for k in np.arange(1.05, 2.01, .05):                                                   # 2016-22 decides how much is borrowed
        e = x(k)[:"2022"]
        if (e / e.cummax() - 1).min() < (base[:"2022"] / base[:"2022"].cummax() - 1).min():
            break
        best = k
    else:
        best = 2.0
    try:
        J[f"X borrowed, stocks {best:.2f}x"] = x(best)
    except NameError:
        best = 1.0
        print("no room to borrow: X already falls as far as D in 2016-22")
    J["X with Bitcoin 10%"] = x(wb=.1)
    J["X with Bitcoin 5%"] = x(wb=.05)
    J["X without Bitcoin"] = x(wb=0)
    J["X without gold futures"] = x(wg=0, wc=0)
    J["-- double costs"] = x(cost=.006, btc=bitcoin(X, cost=.01), au=gold(X) - .0005 / 10)
    late = bitcoin(X).copy()
    p = pd.read_parquet(f"{X['mkt']}/BTC-USD.parquet")
    c = (p.close * X["fx"].reindex(p.index.union(X["fx"].index)).ffill().reindex(p.index)).dropna()
    pos = (c > c.rolling(100).mean()).astype(float).shift(2).fillna(0)
    w = (1 + pos * c.pct_change().fillna(0) - (pos - pos.shift(1).fillna(0)).abs() * .005).cumprod()
    w.index += pd.Timedelta(days=1)
    J["-- Bitcoin a day late"] = x(btc=w.reindex(w.index.union(idx)).ffill().reindex(idx).pct_change().fillna(0))
    J["-- Bitcoin prices from Binance"] = x(btc=bitcoin(X, binance=True))
    J["-- Bitcoin gains a quarter"] = x(btc=bitcoin(X, haircut=.25))
    J["-- Bitcoin gains nothing"] = x(btc=bitcoin(X, haircut=0))
    flat = gold(X) - gold(X).mean()
    J["-- gold only earns its carry"] = x(au=flat)
    J["-- both: quarter Bitcoin, flat gold"] = x(btc=bitcoin(X, haircut=.25), au=flat)
    dt, bt, gt = yearly_tax(d, .208), trade_tax(bitcoin(X), .312), yearly_tax(gold(X), .312)
    J["after tax: D today"] = mix(X, [(1, dt)])
    J["after tax: X"] = x(core=dt, btc=bt, au=gt)
    J["after tax: X, Bitcoin 10%"] = x(core=dt, btc=bt, au=gt, wb=.1)
    T = pd.DataFrame({k: row(v) for k, v in J.items()}).T
    print(T.to_string(float_format=lambda v: f"{v:.1f}"))
    T.to_csv("data/tune/better-system/more_money_x.csv")
    yr = lambda e: pd.concat([pd.Series([1.0], [pd.Timestamp("2015-12-31")]), e.resample("YE").last()]).pct_change().iloc[1:] * 100
    Y = pd.DataFrame({"D": yr(J["D today"]), "X": yr(J["X"]), "X, Bitcoin 10%": yr(J["X with Bitcoin 10%"]), "Bitcoin rule": yr((1 + bitcoin(X)).cumprod()), "gold futures": yr((1 + gold(X)).cumprod())})
    Y.index = [t.year for t in Y.index]
    print("\n" + Y.round(1).to_string())
    s = [str(t.date()) for t in idx[(idx.month % 6 == 1) & (np.r_[True, idx.month[1:] != idx.month[:-1]])]][:18]
    G = [(cagr(x(start=a)) - cagr(mix(X, [(1, d)], start=a))) for a in s]
    print("\nstarted every half year 2016-24, X minus D in points a year:", np.round(G, 1), "| ahead in", sum(g > 0 for g in G), "of", len(G))
    rng, m = np.random.default_rng(1), pd.DataFrame({"X": J["X"].pct_change(), "Y": J["X with Bitcoin 10%"].pct_change(), "D": base.pct_change()}).dropna().values
    R = []
    for _ in range(2000):
        i = (rng.integers(0, len(m) - 63, len(m) // 63 + 1)[:, None] + np.arange(63)).ravel()[:len(m)]
        R.append((1 + m[i]).prod(0) ** (250 / len(m)) * 100 - 100)
    R = np.array(R)
    print(f"reshuffled histories: X behind D in {(R[:, 0] < R[:, 2]).mean():.1%}, X with 10% behind D in {(R[:, 1] < R[:, 2]).mean():.1%} | X 90% range {np.percentile(R[:, 0], [5, 50, 95]).round(1)}, D {np.percentile(R[:, 2], [5, 50, 95]).round(1)}")
    b = bitcoin(X)
    q = pd.read_parquet(f"{X['mkt']}/BTC-USD.parquet").close
    on = q > q.rolling(100).mean()
    print("Bitcoin rule: switches a year", round((on != on.shift()).loc["2016":].sum() / 11, 1), "| in Bitcoin", f"{on.loc['2016':].mean():.0%}", "of days | now", "in" if on.iloc[-1] else "out", round(q.iloc[-1]), "100-day", round(q.rolling(100).mean().iloc[-1]))
