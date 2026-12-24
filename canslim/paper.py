"""Paper portfolio: the system trading its own daily lists, live, from the first stored scan onward.

Two versions (user, 2026-12-22: the 10-stock limit did better, but show the numbers with and without it):
  * paper_* tables: the main one, at most 10 stocks.
  * wholelist_* tables: from the scan of FOLLOW_FROM on, EVERY stock on the day's CAN SLIM list is bought.
    If the cash runs out, new money is put in (column `added`). A new stock gets the size of an average holding (portfolio
    value / the larger of 10 and the number held). `unit` is the value of one rupee put in at the start (time-weighted), so
    added money never looks like profit. A stock that leaves the list is kept until a sell rule fires.

Everything else (canslim.portfolio with data/tune/final.json):
  * 10 slots, equal weight of current equity, max 3 per industry
  * SELL signal when a holding fails any rule or ranks > 30 among passing stocks (or drops out of the universe)
    on SELL_CONFIRM (3) scans in a row, or at once after a close 8% below the buy price (STOP)
  * BUY the highest-RS passing stocks into free slots, only when the market is CONFIRMED_UPTREND or
    UPTREND_UNDER_PRESSURE
  * signals at the scan-day close, filled at the NEXT trading day's open; 0.3% cost each side;
    idle cash earns nothing
Rebuilt from scratch from data/canslim.db on every run, so it is reproducible and can't drift.
Starts with Rs 10,00,000. Nothing is ever ordered.

Also builds the "sold, still watching" list: every stock that left the CAN SLIM list or was sold by the paper
portfolio in the last 24 months, with where it is now and whether it qualifies again.

usage: python -m canslim.paper
"""
from pathlib import Path

import numpy as np
import pandas as pd

from canslim import db
from canslim.data import adjust
from canslim.holdings import PRICES, SELL_CONFIRM, STOP

CAPITAL, N, KEEP_RANK, MAX_PER_GROUP, COST, CASH_YIELD = 1_000_000.0, 10, 30, 3, 0.003, 0.0     # idle cash earns nothing (user choice 2026-10-08)
FOLLOW_FROM = "2026-09-30"                # the whole-list version: a replay from the first scan, like the main one
BUY_STATES = ("CONFIRMED_UPTREND", "UPTREND_UNDER_PRESSURE")


SCHEMA = """
CREATE TABLE IF NOT EXISTS paper_trades(
  symbol TEXT, signal_date TEXT, entry_date TEXT, entry REAL, shares REAL, exit_signal_date TEXT, exit_date TEXT,
  exit REAL, ret REAL, why TEXT, status TEXT);
CREATE TABLE IF NOT EXISTS paper_equity(
  date TEXT PRIMARY KEY, equity REAL, cash REAL, invested REAL, n_pos INTEGER, market TEXT, nifty500 REAL, nifty50 REAL,
  added REAL, unit REAL);
CREATE TABLE IF NOT EXISTS paper_pending(signal_date TEXT, symbol TEXT, side TEXT, reason TEXT);
CREATE TABLE IF NOT EXISTS wholelist_trades(
  symbol TEXT, signal_date TEXT, entry_date TEXT, entry REAL, shares REAL, exit_signal_date TEXT, exit_date TEXT,
  exit REAL, ret REAL, why TEXT, status TEXT);
CREATE TABLE IF NOT EXISTS wholelist_equity(
  date TEXT PRIMARY KEY, equity REAL, cash REAL, invested REAL, n_pos INTEGER, market TEXT, nifty500 REAL, nifty50 REAL,
  added REAL, unit REAL);
CREATE TABLE IF NOT EXISTS wholelist_pending(signal_date TEXT, symbol TEXT, side TEXT, reason TEXT);
CREATE TABLE IF NOT EXISTS watching(
  symbol TEXT, source TEXT, left_date TEXT, left_price REAL, close REAL, since_left REAL, rs REAL,
  sys_rank INTEGER, n_fail INTEGER, failed TEXT, status TEXT, as_of TEXT);
"""

_px = {}


def ohlc(sym: str) -> pd.DataFrame:
    """Split/bonus-adjusted bars: without it a split in a held stock looks like a crash and fires the stop."""
    if sym not in _px:
        f = PRICES / f"NSE_{sym.replace('&', 'and')}-EQ.parquet"
        df = pd.read_parquet(f) if f.exists() else pd.DataFrame(columns=["open", "high", "low", "close", "volume"])
        df.index = pd.to_datetime(df.index)
        _px[sym] = adjust(df[~df.index.duplicated()].sort_index()) if len(df) else df
    return _px[sym]


def next_open(sym: str, after: str):
    """(date, open) of the first trading day after `after`, or None if not in the data yet."""
    df = ohlc(sym)
    nxt = df[df.index > pd.Timestamp(after)]
    nxt = nxt[nxt.open.notna()]
    return (nxt.index[0], float(nxt.open.iloc[0])) if len(nxt) else None


def close_on(sym: str, d: str):
    s = ohlc(sym).close.loc[:pd.Timestamp(d)].dropna()
    return float(s.iloc[-1]) if len(s) else np.nan


TOP_FROM = "2026-12-24"        # from this scan on, new money pays for a picked stock when the cash runs out (user, 2026-12-24)


def simulate(dates, market: dict, snap, lists: dict, opens=next_open, closes=close_on, follow_from: str | None = None,
             gate: bool = True, top_from: str | None = None) -> dict:
    """The portfolio over `dates`. snap(d) -> frame indexed by symbol with sys_rank, n_fail, industry; lists: {date: [the
    CAN SLIM list, best first]}. follow_from: first scan that buys the whole list (None = never, the old 10-slot rule).
    top_from: first scan from which a stock the rules pick is never skipped or cut for lack of cash, new money pays the rest of its slot (user, 2026-12-24).
    A slot is then a tenth of what the first CAPITAL has become, so added money does not make the next buys bigger.
    With either, `added` = money put in so far and `unit` = what one rupee became.
    Shared by the paper portfolio, the Saturday reconcile and the backtest, so they can't drift apart."""
    cash, pos, trades, eq = CAPITAL, {}, [], []
    added, unit, worth = CAPITAL, 1.0, CAPITAL           # money put in so far; value of one rupee; value at the last scan
    pend_buy, pend_sell, prev = [], {}, None
    for d in dates:
        follow, flow = follow_from is not None and prev is not None and prev >= follow_from, 0.0
        top_up = top_from is not None and prev is not None and prev >= top_from
        # 1) fill yesterday's signals at the next open (only once that day's prices exist, i.e. <= d)
        if prev is not None:
            for s, why in list(pend_sell.items()):
                f = opens(s, prev)
                if f and f[0] <= pd.Timestamp(d):
                    h = pos.pop(s)
                    cash += h["shares"] * f[1] * (1 - COST)
                    trades.append({**h, "exit_signal_date": prev, "exit_date": f"{f[0]:%Y-%m-%d}", "exit": f[1],
                                   "ret": f[1] / h["entry"] * (1 - COST) ** 2 - 1, "why": why, "status": "closed"})
                    del pend_sell[s]
            if pend_buy:
                equity = cash + sum(h["shares"] * closes(s, prev) for s, h in pos.items())
                slot = CAPITAL * unit / N if top_up else equity / (max(N, len(pos)) if follow else N)
                for s in pend_buy:
                    f = opens(s, prev)
                    if not f or f[0] > pd.Timestamp(d) or s in pos or (not follow and not top_up and cash < slot * 0.5):
                        continue
                    if (follow or top_up) and cash < slot:               # not enough cash: put new money in
                        flow += slot - cash
                        cash = slot
                    spend = min(slot, cash)
                    pos[s] = {"symbol": s, "signal_date": prev, "entry_date": f"{f[0]:%Y-%m-%d}", "entry": f[1],
                              "shares": spend * (1 - COST) / f[1]}
                    cash -= spend
                pend_buy = []
            cash *= (1 + CASH_YIELD) ** ((pd.Timestamp(d) - pd.Timestamp(prev)).days / 365)
        # 2) mark to market; new money came in at the open, before the day's gain or loss
        inv = sum(h["shares"] * closes(s, d) for s, h in pos.items())
        st = market.get(d, "?")
        added, unit, worth = added + flow, unit * (cash + inv) / (worth + flow), cash + inv
        eq.append({"date": d, "equity": worth, "cash": cash, "invested": inv, "n_pos": len(pos), "market": st,
                   "added": added, "unit": unit})
        # 3) signals at the close
        sn = snap(d)
        for s, h in pos.items():
            if s in pend_sell:
                continue
            if closes(s, d) <= h["entry"] * (1 - STOP):              # stop-loss: no waiting
                pend_sell[s] = f"{STOP:.0%} stop"
                continue
            why = ("left the universe" if s not in sn.index else "fails a rule" if sn.at[s, "n_fail"] > 0
                   else f"rank > {KEEP_RANK}" if pd.isna(sn.at[s, "sys_rank"]) or sn.at[s, "sys_rank"] > KEEP_RANK
                   else "")
            h["nfail"] = h.get("nfail", 0) + 1 if why else 0      # failing scans in a row
            if why and h["nfail"] >= SELL_CONFIRM:
                pend_sell[s] = f"{why} ({SELL_CONFIRM} scans in a row)"
        if st in BUY_STATES or not gate:
            if follow_from is not None and d >= follow_from:
                pend_buy = [s for s in lists.get(d, []) if s not in pos]
            else:
                keep = [s for s in pos if s not in pend_sell]
                free = N - len(keep)
                groups = sn.industry.reindex(keep).value_counts().to_dict()
                for s, r in sn[sn.n_fail == 0].sort_values("sys_rank").iterrows():
                    if free <= 0:
                        break
                    if s in pos:
                        continue
                    if r.industry and groups.get(r.industry, 0) >= MAX_PER_GROUP:
                        continue
                    pend_buy.append(s)
                    groups[r.industry] = groups.get(r.industry, 0) + 1
                    free -= 1
        prev = d
    for s, h in pos.items():
        px = closes(s, prev)
        trades.append({**h, "exit_signal_date": None, "exit_date": None, "exit": px,
                       "ret": px / h["entry"] - 1,
                       "why": ("SELL signal - fills next open" if s in pend_sell
                               else f"failing {h['nfail']} of {SELL_CONFIRM} scans" if h.get("nfail") else ""),
                       "status": "open"})
    return {"eq": eq, "trades": trades, "buy": pend_buy, "sell": pend_sell, "n_pos": len(pos)}


def run(c=None) -> dict:
    own = c is None
    c = c or db.connect()
    c.executescript(SCHEMA)
    have = [r[1] for r in c.execute("PRAGMA table_info(paper_equity)")]
    for col in ("nifty50", "added", "unit"):
        if col not in have:
            c.execute(f"ALTER TABLE paper_equity ADD COLUMN {col} REAL")
    dates = [r[0] for r in c.execute("SELECT DISTINCT date FROM snapshot ORDER BY date")]
    last = dates[-1] if dates else None
    lists = {}
    for d, s in c.execute("SELECT date, symbol FROM picks WHERE list='canslim' ORDER BY date, rank"):
        lists.setdefault(d, []).append(s)
    market = dict(c.execute("SELECT date, state FROM market"))
    snaps = {d: g.set_index("symbol") for d, g in
             pd.read_sql_query("SELECT date, symbol, sys_rank, n_fail, industry, rs FROM snapshot", c).groupby("date")}
    bench = {}
    for col, name in (("nifty500", "NIFTY500"), ("nifty50", "NIFTY50")):
        ix = pd.read_parquet(PRICES / f"NSE_{name}-INDEX.parquet")["close"]
        ix.index = pd.to_datetime(ix.index)
        bench[col] = [float(ix.loc[:pd.Timestamp(d)].iloc[-1]) for d in dates]
    out = {}
    for kind, follow, why_buy in (("paper", None, "top passing, free slot"), ("wholelist", FOLLOW_FROM, "on the list")):
        r = simulate(dates, market, snaps.get, lists, follow_from=follow, top_from=None if follow else TOP_FROM)
        T = pd.DataFrame(r["trades"], columns=["symbol", "signal_date", "entry_date", "entry", "shares", "exit_signal_date",
                                               "exit_date", "exit", "ret", "why", "status"])
        E = pd.DataFrame(r["eq"]).assign(**bench)
        P = pd.DataFrame([{"signal_date": last, "symbol": s, "side": "BUY", "reason": why_buy} for s in r["buy"]] +
                         [{"signal_date": last, "symbol": s, "side": "SELL", "reason": w} for s, w in r["sell"].items()],
                         columns=["signal_date", "symbol", "side", "reason"])
        tables = {f"{kind}_trades": T, f"{kind}_equity": E, f"{kind}_pending": P}
        if kind == "paper":
            W = tables["watching"] = watching(c, T, last)
            e = E.iloc[-1] if len(E) else None
            out = {"as_of": last, "equity": None if e is None else round(e.equity), "positions": r["n_pos"],
                   "closed": int((T.status == "closed").sum()), "pending": len(P), "watching": len(W)}
        else:
            out["whole list"] = {"positions": r["n_pos"], "pending": len(P)}
        for name, df in tables.items():
            c.execute(f"DELETE FROM {name}")
            if len(df):
                df.to_sql(name, c, if_exists="append", index=False)
    c.commit()
    if own:
        c.close()
    return out


def watching(c, T: pd.DataFrame, as_of: str | None) -> pd.DataFrame:
    if as_of is None:
        return pd.DataFrame()
    cutoff = f"{pd.Timestamp(as_of) - pd.DateOffset(months=24):%Y-%m-%d}"
    picks = pd.read_sql_query("SELECT date, symbol, close FROM picks WHERE list='canslim' AND date>=? ORDER BY date",
                              c, params=[cutoff])
    rows = {}
    days = sorted(picks.date.unique())
    for i in range(1, len(days)):
        before = picks[picks.date == days[i - 1]].set_index("symbol")
        now = set(picks[picks.date == days[i]].symbol)
        for s in before.index.difference(list(now)):
            rows[s] = {"symbol": s, "source": "left CAN SLIM list", "left_date": days[i],
                       "left_price": close_on(s, days[i])}
    for t in T[(T.status == "closed") & (T.exit_date >= cutoff)].itertuples():
        rows[t.symbol] = {"symbol": t.symbol, "source": "sold by paper portfolio", "left_date": t.exit_date,
                          "left_price": t.exit}
    if not rows:
        return pd.DataFrame()
    W = pd.DataFrame(rows.values())
    on_list = set(picks[picks.date == days[-1]].symbol) if days else set()
    W = W[~W.symbol.isin(on_list)]
    snap = pd.read_sql_query("SELECT symbol, rs, sys_rank, n_fail, failed FROM snapshot WHERE date=?",
                             c, params=[as_of]).set_index("symbol")
    W = W.join(snap, on="symbol")
    W["close"] = [close_on(s, as_of) for s in W.symbol]
    W["since_left"] = W.close / W.left_price - 1

    def status(r):
        if pd.isna(r.n_fail):
            return "out of the universe"
        if r.n_fail == 0 and pd.notna(r.sys_rank) and r.sys_rank <= KEEP_RANK:
            return "QUALIFIES AGAIN"
        if r.n_fail == 1:
            return "1 rule away"
        return "not qualifying"
    W["status"] = W.apply(status, axis=1)
    W["as_of"] = as_of
    return W[["symbol", "source", "left_date", "left_price", "close", "since_left", "rs", "sys_rank", "n_fail",
              "failed", "status", "as_of"]]


if __name__ == "__main__":
    print(run())
