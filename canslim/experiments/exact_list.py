"""Backtest of the picks portfolio itself: hold exactly the top-10 list, sell a stock the day it drops off.

(User, 2026-12-19: "when it drops out of the list we sell it, that was the whole point".) The system backtest sells
on 3 failing scans in a row / rank > 30 / an 8% stop, which is a different rule. Here the daily lists (top 10 by RS
among stocks passing every rule, at most 3 per industry, as canslim.daily builds them) are fed to the same
simulate() as the live picks portfolio (canslim/picktrack.py): next-open fills, 0.3% cost, idle cash earns nothing.

usage: python -m canslim.experiments.exact_list
"""
import sqlite3

import numpy as np
import pandas as pd

from canslim import db, picktrack
from canslim.exp import Ctx

PERIODS = {"2016-22": ("2016-01-01", "2022-12-31"), "2023-now": ("2023-01-01", None), "all": ("2016-01-01", None)}


def lists_of(score: pd.DataFrame, ind: dict, n: int = 10, per: int = 3) -> dict:
    out, cols = {}, np.array(score.columns)
    for d, v in zip(score.index, score.values):
        ok = np.flatnonzero(~np.isnan(v))
        picks, cnt = [], {}
        for s in cols[ok[np.argsort(-v[ok], kind="stable")]]:
            g = ind.get(s)
            if g and cnt.get(g, 0) >= per:
                continue
            cnt[g] = cnt.get(g, 0) + 1
            picks.append(s)
            if len(picks) == n:
                break
        out[f"{d:%Y-%m-%d}"] = picks
    return out


def grace(lists: dict, n: int) -> dict:
    """Sell only after n lists in a row without the stock (n = 1: at once)."""
    ks, out = list(lists), {}
    for i, d in enumerate(ks):
        cur = list(lists[d])
        for k in ks[max(0, i - n + 1):i]:
            cur += [s for s in lists[k] if s not in cur]
        out[d] = cur
    return out


def fills(P):
    O, C = P["open"], P["close"].ffill()
    days, col = O.index, {s: i for i, s in enumerate(O.columns)}
    ov, cv, at = O.values, C.reindex(columns=O.columns).values, {f"{d:%Y-%m-%d}": i for i, d in enumerate(days)}

    def opens(s, d):
        j = col[s]
        for k in range(at[d] + 1, len(days)):
            if ov[k, j] == ov[k, j]:
                return days[k], float(ov[k, j])
        return None
    return opens, lambda s, d: float(cv[at[d], col[s]])


def stat(eq: pd.Series) -> dict:
    r, y = eq.pct_change().dropna(), (eq.index[-1] - eq.index[0]).days / 365.25
    return {"a year %": ((eq.iloc[-1] / eq.iloc[0]) ** (1 / y) - 1) * 100, "Sharpe": r.mean() / r.std() * 252 ** .5,
            "worst fall %": (eq / eq.cummax() - 1).min() * 100}


def main():
    ctx = Ctx(daily=True)
    lab = ctx.lab
    L = lists_of(ctx.score, lab.ind)
    c = sqlite3.connect(db.DB)
    stored = picktrack.load_lists(c)
    both = [d for d in stored if d in L]
    same = sum(set(stored[d]) == set(L[d]) for d in both)
    print(f"check: {same} of {len(both)} stored live lists are identical to the backtest's lists; data to {list(L)[-1]}")
    opens, closes = fills(lab.P)
    n500 = ctx.index("NIFTY500") if (db.ROOT / "data/indices/NIFTY500.parquet").exists() else picktrack.index_px("NIFTY500").close
    rows, curves = [], {}
    for name, (a, b) in PERIODS.items():
        sub = {d: l for d, l in L.items() if d >= a and (b is None or d <= b)}
        yrs = len(sub) / 248
        for n in (1, 3, 5):
            eq, tr, _ = picktrack.simulate(grace(sub, n), opens, closes)
            e = pd.Series({pd.Timestamp(x["date"]): x["equity"] for x in eq})
            T = pd.DataFrame(tr)
            T = T[T.status == "closed"]
            hold = (pd.to_datetime(T.exit_date) - pd.to_datetime(T.entry_date)).dt.days
            rows.append({"period": name, "system": "sell when off the list" if n == 1 else f"sell after {n} lists without it",
                         **stat(e), "sales a year": len(T) / yrs, "won %": (T.pnl > 0).mean() * 100,
                         "median days": hold.median()})
            curves[name, n] = e
        r = ctx.run(cfg=ctx.cfg(cash_yield=0.0), period=(a, b))
        rows.append({"period": name, "system": "rules (3 fails, rank 30, 8% stop)", **stat(r.equity),
                     "sales a year": len(r.trades) / yrs, "won %": (r.trades.ret > 0).mean() * 100})
        x = n500.reindex(curves[name, 1].index).ffill().dropna()
        rows.append({"period": name, "system": f"Nifty 500 (from {x.index[0]:%Y-%m-%d})", **stat(x)})
    print(pd.DataFrame(rows).round(2).to_string(index=False))
    e, x = curves["all", 1], n500.reindex(curves["all", 1].index).ffill()
    y = pd.DataFrame({"list %": e.groupby(e.index.year).last(), "Nifty 500 %": x.groupby(x.index.year).last()})
    first = pd.DataFrame({"list %": e.iloc[:1].values, "Nifty 500 %": x.iloc[:1].values}, index=[y.index[0] - 1])
    print((pd.concat([first, y]).pct_change().dropna() * 100).round(1).to_string())
    w = 54
    behind = (e.pct_change(w) < x.pct_change(w))[w:].mean() * 100
    print(f"{w}-scan windows in which the list was behind the Nifty 500: {behind:.0f}%")


if __name__ == "__main__":
    main()
