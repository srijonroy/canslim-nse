"""Paper portfolio that has nothing to do with CAN SLIM: half in 20 momentum stocks, half in gold.

(User, 2026-12-20: find a system apart from CAN SLIM. Study: studies/other_system, plan data/tune/other-system/PLAN.md.)
Uses prices only: no earnings, no market timing, no stop-loss. Looked at once a month.
  signal   the close of the first trading day of a month
  pool     the 300 most traded stocks (median daily value, 126 sessions), price Rs 20+, traded for a year
  score    6- and 12-month return, last month left out, each divided by 1-year volatility; mean of the two z-scores
  stocks   the best 20. One that is held stays while it ranks in the best 40
  money    half in the stocks, half in GOLDBEES, set back to half and half each month; a kept stock is only topped up or trimmed
           when the kept ones are more than 5% away from their share. 0.3% a side on stocks, 0.1% on gold
  fills    next open; a sale that can't be filled is tried again every day, a buy that can't be filled goes to gold
Each month's ranking is stored once (momgold_picks) and never rewritten. Nothing is ever ordered.

usage: python -m canslim.momgold
"""
from datetime import date, datetime, timedelta

import numpy as np
import pandas as pd

from canslim import db
from canslim.data import ROOT, adjust

START, CAPITAL, N, KEEP, POOL, COST, GOLD_COST, BAND = "2026-09-30", 1_000_000.0, 20, 40, 300, 0.003, 0.001, 0.05
GOLD = "GOLDBEES"
GOLD_FILE = ROOT / "data" / "funds" / f"NSE_{GOLD}-EQ.parquet"      # not data/prices: it must not enter the stock universe
SCHEMA = """
CREATE TABLE IF NOT EXISTS momgold_picks(
  date TEXT, rank INTEGER, symbol TEXT, score REAL, ret6 REAL, ret12 REAL, found TEXT, PRIMARY KEY(date, symbol));
CREATE TABLE IF NOT EXISTS momgold_equity(
  date TEXT PRIMARY KEY, equity REAL, cash REAL, gold REAL, stocks REAL, n_pos INTEGER, nifty500 REAL, nifty50 REAL);
CREATE TABLE IF NOT EXISTS momgold_trades(
  symbol TEXT, entry_date TEXT, entry REAL, shares REAL, invested REAL, exit_date TEXT, exit REAL, value REAL, pnl REAL,
  ret REAL, status TEXT);
CREATE TABLE IF NOT EXISTS momgold_pending(signal_date TEXT, symbol TEXT, side TEXT);
"""


def update_gold(fyers) -> None:
    from canslim import prices
    old = pd.read_parquet(GOLD_FILE)
    end = date.today() if datetime.now().hour >= 16 else date.today() - timedelta(days=1)
    start = old.index[-1].date() + timedelta(days=1)
    if start > end:
        return
    new = prices._fetch(fyers, f"NSE:{GOLD}-EQ", start, end)
    if len(new):
        df = pd.concat([old, new[new.index <= pd.Timestamp(end)]])
        df[~df.index.duplicated(keep="last")].sort_index().to_parquet(GOLD_FILE)


def ranking(close: pd.DataFrame, value: pd.DataFrame, day, price: pd.DataFrame | None = None, ok=None) -> pd.DataFrame:
    """Best KEEP stocks at the close of `day`, from data up to that day only."""
    c, v = close.loc[:day].iloc[-264:], value.loc[:day].iloc[-126:].fillna(0)
    liq = v.median()
    pool = (liq.rank(ascending=False) <= POOL) & (liq > 0) & (c.iloc[-252:].notna().sum() >= 235)
    pool &= (c if price is None else price.loc[:day]).iloc[-1] >= 20
    if ok is not None:
        pool &= ok
    f = c.ffill(limit=10).loc[:, pool]
    r = f.pct_change(fill_method=None).iloc[-252:]
    vol = r.std().where(r.notna().sum() >= 230)
    r6, r12 = (f.iloc[-22] / f.iloc[-k - 1] - 1 for k in (126, 252))
    z = lambda x: ((x - x.mean()) / x.std()).clip(-3, 3)
    s = (z(r6 / vol) + z(r12 / vol)) / 2
    out = pd.DataFrame({"score": s, "ret6": r6, "ret12": r12}).dropna().sort_values("score", ascending=False, kind="stable")[:KEEP]
    return out.rename_axis("symbol").reset_index()


def signal_days(days) -> list:
    """First trading day of every month."""
    d = pd.Series(pd.DatetimeIndex(days))
    return list(d.groupby([d.dt.year, d.dt.month]).min())


def simulate(picks: dict, opens: pd.DataFrame, closes: pd.DataFrame, gold: pd.DataFrame, capital=CAPITAL, cost=COST, gone=None) -> dict:
    """picks: {signal day: [symbols, best first]}; gold: open / close. Days = the index of `closes`.
    gone: {symbol: last day it ever traded}; a holding is written down by half after it."""
    cash, gu, pos, sell, order = capital, 0.0, {}, set(), None
    eq, trades, g_last, seen = [], [], np.nan, set()
    for d in closes.index:
        o, c = opens.loc[d], closes.loc[d]
        go, gc = gold.open.get(d, np.nan), gold.close.get(d, np.nan)
        for s in [s for s in pos if gone and s in gone and d > gone[s]]:
            h = pos.pop(s)
            cash += h["shares"] * h["px"] / 2
            sell.discard(s)
            trades.append(_done(h, d, h["px"] / 2, h["shares"] * h["px"] / 2))
        for s in list(sell):
            if np.isfinite(o.get(s, np.nan)):
                h = pos.pop(s)
                sell.discard(s)
                got = h["shares"] * o[s] * (1 - cost)
                cash += got
                trades.append(_done(h, d, o[s], got))
        if order is not None:
            g_px = go if np.isfinite(go) else g_last
            if np.isfinite(g_px):                                    # sell the gold on paper, buy back what is left over
                total = cash + gu * g_px + sum(h["shares"] * h["px"] for h in pos.values())
            else:
                total = cash + sum(h["shares"] * h["px"] for h in pos.values())
            slot = total / 2 / N
            kept = [s for s in pos if s not in sell]
            have = sum(pos[s]["shares"] * pos[s]["px"] for s in kept)
            k = slot * len(kept) / have if have else 1.0
            if abs(k - 1) > BAND:
                for s in kept:
                    if np.isfinite(o.get(s, np.nan)):
                        h, n = pos[s], pos[s]["shares"] * (k - 1)
                        if n > 0:
                            h["invested"] += n * o[s] / (1 - cost)
                            cash -= n * o[s] / (1 - cost)
                        else:
                            got = -n * o[s] * (1 - cost)
                            h["banked"] += got
                            cash += got
                        h["shares"] += n
            for s in order:
                if np.isfinite(o.get(s, np.nan)):
                    pos[s] = {"symbol": s, "entry_date": d, "entry": o[s], "shares": slot * (1 - cost) / o[s], "invested": slot,
                              "banked": 0.0, "px": o[s]}
                    cash -= slot
            if np.isfinite(g_px):
                if cash < 0:
                    gu -= -cash / (g_px * (1 - GOLD_COST))
                else:
                    gu += cash * (1 - GOLD_COST) / g_px
                cash = 0.0
            order = None
        for s, h in pos.items():
            if np.isfinite(c.get(s, np.nan)):
                h["px"] = c[s]
        g_last = gc if np.isfinite(gc) else g_last
        worth, g = sum(h["shares"] * h["px"] for h in pos.values()), gu * g_last if gu else 0.0
        eq.append({"date": d, "equity": cash + g + worth, "cash": cash, "gold": g, "stocks": worth, "n_pos": len(pos)})
        if d in picks and d not in seen:
            seen.add(d)
            best = picks[d]
            stay = [s for s in pos if s in best[:KEEP]]
            sell = set(pos) - set(stay)
            order = [s for s in best if s not in pos][:max(N - len(stay), 0)]
    held = [{**_done(h, None, h["px"], h["shares"] * h["px"]), "status": "open"} for h in pos.values()]
    return {"eq": pd.DataFrame(eq), "trades": trades + held, "buy": order or [], "sell": sorted(sell)}


def _done(h, d, px, got) -> dict:
    back = got + h["banked"]
    return {"symbol": h["symbol"], "entry_date": h["entry_date"], "entry": h["entry"], "shares": h["shares"], "invested": h["invested"],
            "exit_date": d, "exit": px, "value": got, "pnl": back - h["invested"], "ret": back / h["invested"] - 1, "status": "closed"}


def run(c=None, P: dict | None = None) -> dict:
    from canslim import data
    from canslim.picktrack import N50, N500, index_at, index_px
    own, c = c is None, c or db.connect()
    c.executescript(SCHEMA)
    P = P or data.panels()
    C, gold = P["close"], adjust(pd.read_parquet(GOLD_FILE))
    days = C.loc[START:].index
    stored = {r[0] for r in c.execute("SELECT DISTINCT date FROM momgold_picks")}
    for d in signal_days(C.index):
        if d > pd.Timestamp(START) and f"{d:%Y-%m-%d}" not in stored:
            r = ranking(C, C * P["volume"], d)
            c.executemany("INSERT OR IGNORE INTO momgold_picks VALUES(?,?,?,?,?,?,?)",
                          [(f"{d:%Y-%m-%d}", i + 1, x.symbol, x.score, x.ret6, x.ret12, f"{days[-1]:%Y-%m-%d}") for i, x in enumerate(r.itertuples())])
    picks = {}
    for d, s in c.execute("SELECT date, symbol FROM momgold_picks ORDER BY date, rank"):
        picks.setdefault(pd.Timestamp(d), []).append(s)
    r = simulate(picks, P["open"].loc[days], C.loc[days], gold)
    E, T, last = r["eq"], pd.DataFrame(r["trades"]), f"{days[-1]:%Y-%m-%d}"
    for col, name in (("nifty500", N500), ("nifty50", N50)):
        cl = index_px(name).close
        E[col] = [index_at(cl, d) for d in E.date]
    for df in (E, T):
        for k in ("date", "entry_date", "exit_date"):
            if k in df:
                df[k] = pd.to_datetime(df[k]).dt.strftime("%Y-%m-%d").where(df[k].notna(), None)
    Q = pd.DataFrame([{"signal_date": last, "symbol": s, "side": w} for w, x in (("BUY", r["buy"]), ("SELL", r["sell"])) for s in x])
    for name, df in (("equity", E), ("trades", T), ("pending", Q)):
        c.execute(f"DELETE FROM momgold_{name}")
        if len(df):
            df.to_sql(f"momgold_{name}", c, if_exists="append", index=False)
    c.commit()
    if own:
        c.close()
    stale = gold.index[-1] < days[-1]
    return {"as_of": last, "equity": round(E.equity.iloc[-1]), "stocks held": int(E.n_pos.iloc[-1]),
            "gold": round(E.gold.iloc[-1]), **({"WARNING": f"gold price is from {gold.index[-1]:%Y-%m-%d}"} if stale else {})}


if __name__ == "__main__":
    print(run())
