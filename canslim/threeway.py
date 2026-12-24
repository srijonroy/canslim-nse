"""Paper portfolio that is not CAN SLIM: a third in 20 momentum stocks, a third in gold, a third in US technology.

(User, 2026-12-20: find something better, on your own. Study: studies/better_system/stack.py, plan data/tune/better-system/PLAN7.md.)
  two thirds  the Momentum + gold portfolio (canslim/momgold.py), unchanged: half stocks, half gold
  one third   QQQ, the Nasdaq-100 fund listed in the US, in rupees. Not MON100, the fund on the NSE: in December 2026 it
              traded about 23% above what it holds, and that gap comes and goes
  reset       decided on the first trading day of a month with momgold's ranking; QQQ trades at that night's US close, the rest
              at the next open in India. 1% on what is moved (currency conversion and fees)
On an Indian day the US part is worth the last US close before it. Prices and the dollar rate come from Yahoo.
No forecast, no stop-loss, no earnings data. Runs after momgold. Nothing is ever ordered.

usage: python -m canslim.threeway
"""
from datetime import date, timedelta

import numpy as np
import pandas as pd

from canslim import db
from canslim.data import ROOT
from canslim.momgold import START

CAPITAL, SHARE, COST = 1_000_000.0, 1 / 3, 0.01
US_FILE = ROOT / "data" / "funds" / "US_QQQ.parquet"             # date (US), usd, inr per dollar
SCHEMA = """
CREATE TABLE IF NOT EXISTS threeway_equity(
  date TEXT PRIMARY KEY, equity REAL, stocks REAL, gold REAL, us REAL, cash REAL, nifty500 REAL, nifty50 REAL);
CREATE TABLE IF NOT EXISTS threeway_moves(date TEXT, price REAL, units REAL, amount REAL);
"""


def update_us() -> None:
    """Adds finished US days. A stored day is never rewritten."""
    import yfinance as yf
    old = pd.read_parquet(US_FILE) if US_FILE.exists() else pd.DataFrame(columns=["usd", "inr"], dtype=float)
    start = old.index[-1].date() - timedelta(days=15) if len(old) else date(2026, 8, 1)
    x = yf.download(["QQQ", "INR=X"], start=start.isoformat(), end=date.today().isoformat(), progress=False, auto_adjust=False)["Close"]
    x.index = pd.DatetimeIndex(x.index).tz_localize(None).normalize()
    fx = x["INR=X"].dropna()
    fx = fx[(fx / fx.rolling(7, min_periods=1).median() - 1).abs() < 0.03]          # Yahoo prints a wrong rate now and then
    new = pd.DataFrame({"usd": x["QQQ"], "inr": fx.reindex(x.index.union(fx.index)).ffill().reindex(x.index)}).dropna()
    new = new[new.index < pd.Timestamp(date.today())]
    if len(old):
        new = new[new.index > old.index[-1]]
    if len(new):
        US_FILE.parent.mkdir(parents=True, exist_ok=True)
        df = pd.concat([old, new]) if len(old) else new
        df.rename_axis("date").to_parquet(US_FILE)


def in_india(us: pd.DataFrame, days) -> pd.DataFrame:
    """Rupee value of one QQQ unit on Indian days: the last US close before that day."""
    v = us.usd * us.inr
    k = us.index.searchsorted(days) - 1                                   # strictly before: the US closes after India
    p = pd.Series(np.where(k >= 0, v.values[np.maximum(k, 0)], np.nan), index=days)
    return pd.DataFrame({"open": p, "close": p})


def simulate(mg: pd.Series, fund: pd.DataFrame, signals, share=SHARE, cost=COST) -> dict:
    """mg: daily value of the momentum + gold portfolio. fund: open / close. signals: days on which a reset is decided.
    Starts with 1 rupee in momentum + gold's share and cash. A reset that finds no fund price is tried again the next day."""
    days = mg.index
    r = mg.pct_change().fillna(0).values
    fo, fc = fund.open.reindex(days).values, fund.close.reindex(days).values
    a, cash, units, px, due = 1 - share, share, 0.0, np.nan, False
    signals, out, moves = set(signals), [], []
    for i, d in enumerate(days):
        if due and np.isfinite(fo[i]):
            have = units * fo[i]
            total = a + cash + have
            move = total * share - have
            fee = abs(move) * cost
            units += (move - (fee if move > 0 else 0)) / fo[i]
            a, cash, px, due = total * (1 - share) - (fee if move < 0 else 0), 0.0, fo[i], False
            moves.append((d, fo[i], move / fo[i], move))
        a *= 1 + r[i]
        if np.isfinite(fc[i]):
            px = fc[i]
        out.append((a, units * px if units else 0.0, cash))
        due = due or d in signals
    return {"eq": pd.DataFrame(out, index=days, columns=["mg", "us", "cash"]), "moves": moves, "due": due}


def run(c=None) -> dict:
    from canslim.picktrack import N50, N500, index_at, index_px
    own, c = c is None, c or db.connect()
    c.executescript(SCHEMA)
    M = pd.read_sql("SELECT date, equity, stocks, gold FROM momgold_equity ORDER BY date", c, parse_dates=["date"]).set_index("date")
    sig = [pd.Timestamp(x[0]) for x in c.execute("SELECT DISTINCT date FROM momgold_picks WHERE date > ?", (START,))]
    us = pd.read_parquet(US_FILE)
    r = simulate(M.equity, in_india(us, M.index), sig)
    e = r["eq"] * CAPITAL
    st, go = e.mg * M.stocks / M.equity, e.mg * M.gold / M.equity
    E = pd.DataFrame({"date": e.index.strftime("%Y-%m-%d"), "equity": e.sum(axis=1).values, "stocks": st.values,
                      "gold": go.values, "us": e.us.values, "cash": (e.cash + e.mg - st - go).values})
    for col, name in (("nifty500", N500), ("nifty50", N50)):
        cl = index_px(name).close
        E[col] = [index_at(cl, d) for d in e.index]
    V = pd.DataFrame([(f"{d:%Y-%m-%d}", p, u * CAPITAL, m * CAPITAL) for d, p, u, m in r["moves"]], columns=["date", "price", "units", "amount"])
    for name, df in (("equity", E), ("moves", V)):
        c.execute(f"DELETE FROM threeway_{name}")
        if len(df):
            df.to_sql(f"threeway_{name}", c, if_exists="append", index=False)
    c.commit()
    if own:
        c.close()
    last = e.index[-1]
    stale = {"WARNING": f"QQQ price is from {us.index[-1]:%Y-%m-%d}"} if (last - us.index[-1]).days > 5 else {}
    return {"as_of": f"{last:%Y-%m-%d}", "equity": round(E.equity.iloc[-1]), "US fund": round(E.us.iloc[-1]), "reset at next open": r["due"], **stale}


if __name__ == "__main__":
    print(run())
