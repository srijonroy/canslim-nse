"""Experimental paper portfolio: the main portfolio's rules, with the idle cash parked in NIFTYBEES (a Nifty 50 ETF).
Also the "same rules, already running" line on the main portfolio's page.

(User, 2026-12-19: idle cash should sit in a fund that is easy to get in and out of; the main paper portfolio,
canslim/paper.py, must stay as it is, so this only reads the same scans.)
Stocks: exactly the main rules - 10 slots, max 3 per industry, sell after SELL_CONFIRM failing scans in a row (a rule
failed or rank > 30) or after a close 8% below the buy price, buy only in a market uptrend, next-open fills, 0.3% cost.
Fund:
  * all spare cash goes into NIFTYBEES the next morning; just enough is sold when a stock is bought. It is held in
    corrections too, so this portfolio falls with the market when the main one sits in cash.
  * why NIFTYBEES: about Rs 145 crore traded a day (Jul-Sep 2026); the busiest Nifty 500 ETFs do Rs 1-3 crore
  * units bought on the previous trading day can't pay for a stock yet (not settled: no same-day credit at the broker)
  * price: the ETF's previous close moved by the Nifty 50's own opening gap, 0.1% cost a trade. Its first trade of the
    day is often 1%+ off, so in real life use a limit order near the fair price, never a market order at 9:15.
"Already running": the same rules without the fund, started from what the backtest held on the evening before the first
stored scan (SEED, written by experiments/cash_fund.py). It shows what starting in cash on 30 Sep 2026 cost.
Rebuilt from data/canslim.db on every run. Nothing is ever ordered.

usage: python -m canslim.cashfund
"""
import json
from datetime import date, datetime, timedelta

import pandas as pd

from canslim import db
from canslim.data import ROOT, adjust
from canslim.holdings import SELL_CONFIRM, STOP
from canslim.paper import BUY_STATES, CAPITAL, COST, KEEP_RANK, MAX_PER_GROUP, N, close_on, next_open, ohlc
from canslim.picktrack import N50, N500, index_at, index_px

ETF, FUND_COST, MIN_MOVE = "NIFTYBEES", 0.001, 0.01         # spare cash under 1% of the portfolio is left alone
FUND_FILE = ROOT / "data" / "funds" / f"NSE_{ETF}-EQ.parquet"   # not data/prices: it must not enter the stock universe
SEED = ROOT / "data" / "tune" / "running_seed.json"

SCHEMA = """
CREATE TABLE IF NOT EXISTS cashfund_equity(
  date TEXT PRIMARY KEY, equity REAL, cash REAL, fund REAL, n_pos INTEGER, market TEXT, nifty500 REAL, nifty50 REAL);
CREATE TABLE IF NOT EXISTS cashfund_trades(
  symbol TEXT, signal_date TEXT, entry_date TEXT, entry REAL, shares REAL, invested REAL, exit_signal_date TEXT,
  exit_date TEXT, exit REAL, value REAL, pnl REAL, ret REAL, why TEXT, status TEXT, price_date TEXT);
CREATE TABLE IF NOT EXISTS cashfund_pending(signal_date TEXT, symbol TEXT, side TEXT, reason TEXT);
CREATE TABLE IF NOT EXISTS cashfund_moves(date TEXT, side TEXT, units REAL, price REAL, amount REAL);
CREATE TABLE IF NOT EXISTS running_equity(date TEXT PRIMARY KEY, equity REAL, n_pos INTEGER);
"""


class Fund:
    """Fund prices. bars: date-indexed frame with `fill` (what a morning trade gets) and `close`."""

    def __init__(self, bars: pd.DataFrame, cost: float = FUND_COST):
        self.days, self.fills, self.cost = list(bars.index), list(bars["fill"]), cost
        self.closes = bars["close"]

    def next(self, after: str):
        i = pd.Index(self.days).searchsorted(pd.Timestamp(after), side="right")
        return (self.days[i], float(self.fills[i])) if i < len(self.days) else None

    def close(self, d: str) -> float:
        return float(self.closes.iloc[self.closes.index.searchsorted(pd.Timestamp(d), side="right") - 1])


def fund_bars(etf: pd.DataFrame, index: pd.DataFrame) -> pd.DataFrame:
    """Fair morning price = previous ETF close x the index's opening gap (the ETF's own first print is unreliable)."""
    e = adjust(etf[~etf.index.duplicated()].sort_index())
    gap = (index["open"] / index["close"].shift()).reindex(e.index).fillna(1.0)
    return pd.DataFrame({"fill": (e["close"].shift() * gap).fillna(e["open"]), "close": e["close"]})


def update_fund(fyers) -> None:
    """Add the days missing from the fund's price file (called by the nightly price update)."""
    from canslim import prices
    old = pd.read_parquet(FUND_FILE)
    end = date.today() if datetime.now().hour >= 16 else date.today() - timedelta(days=1)
    start = old.index[-1].date() + timedelta(days=1)
    if start > end:
        return
    new = prices._fetch(fyers, f"NSE:{ETF}-EQ", start, end)
    if len(new):
        df = pd.concat([old, new[new.index <= pd.Timestamp(end)]])
        df[~df.index.duplicated(keep="last")].sort_index().to_parquet(FUND_FILE)


def simulate(passing: dict, market: dict, industry, opens=next_open, closes=close_on, fund: Fund | None = None,
             start: dict | None = None) -> dict:
    """passing: {scan date: [symbols that pass every rule, best rank first]}; industry(symbol, date) -> name or None.
    fund=None: idle cash earns nothing, which is the main portfolio. start: a `state` returned by an earlier call.
    Returns eq (a row per scan), trades, moves (fund trades) and state (to carry on from; its buy / sell fill next)."""
    s0 = start or {}
    cash, prev = s0.get("cash", CAPITAL), s0.get("prev")
    pos = {s: dict(h) for s, h in s0.get("pos", {}).items()}
    buy, sell = list(s0.get("buy", [])), dict(s0.get("sell", {}))
    units, fresh = 0.0, 0.0                              # settled fund units / bought on the last fund trading day
    eq, trades, moves = [], [], []
    for d, ok in passing.items():
        day = pd.Timestamp(d)
        if prev is not None:
            def fill(s):
                f = opens(s, prev)
                return f if f and f[0] <= day else None
            for s in list(sell):
                if not (f := fill(s)):
                    continue                                 # no trade yet: tried again at the next scan
                h = pos.pop(s)
                got = h["shares"] * f[1] * (1 - COST)
                cash += got
                trades.append({**h, "exit_date": f"{f[0]:%Y-%m-%d}", "exit": f[1], "value": got,
                               "pnl": got - h["invested"], "ret": f[1] / h["entry"] * (1 - COST) ** 2 - 1,
                               "why": sell.pop(s), "status": "closed"})
            t = fund.next(prev) if fund else None
            t = t if t and t[0] <= day else None
            equity = cash + sum(h["shares"] * closes(s, prev) for s, h in pos.items())
            if fund:
                equity += (units + fresh) * fund.close(prev)
            slot, free = equity / N, cash + (units * t[1] * (1 - fund.cost) if t else 0.0)
            for s in buy:
                if s in pos or not (f := fill(s)) or free < slot * 0.5:
                    continue
                spend = min(slot, free)
                pos[s] = {"symbol": s, "signal_date": prev, "entry_date": f"{f[0]:%Y-%m-%d}", "entry": f[1],
                          "shares": spend * (1 - COST) / f[1], "invested": spend, "nfail": 0, "exit_signal_date": None}
                free -= spend
                cash -= spend
            if t:
                when = f"{t[0]:%Y-%m-%d}"
                if cash < -1e-6:                             # sell just enough of the fund to pay for the stocks
                    n = min(units, -cash / (t[1] * (1 - fund.cost)))
                    units -= n
                    moves.append({"date": when, "side": "SELL", "units": n, "price": t[1], "amount": -cash})
                    cash = 0.0
                units, fresh = units + fresh, 0.0
                if cash > equity * MIN_MOVE:
                    fresh = cash * (1 - fund.cost) / t[1]
                    moves.append({"date": when, "side": "BUY", "units": fresh, "price": t[1], "amount": cash})
                    cash = 0.0
        inv = sum(h["shares"] * closes(s, d) for s, h in pos.items())
        parked = (units + fresh) * fund.close(d) if fund else 0.0
        eq.append({"date": d, "equity": cash + parked + inv, "cash": cash, "fund": parked, "n_pos": len(pos),
                   "market": market.get(d)})
        rank = {s: i for i, s in enumerate(ok, 1)}
        for s, h in pos.items():
            if s in sell:
                continue
            if closes(s, d) <= h["entry"] * (1 - STOP):
                sell[s] = f"{STOP:.0%} stop"
            else:
                h["nfail"] = 0 if rank.get(s, KEEP_RANK + 1) <= KEEP_RANK else h["nfail"] + 1
                if h["nfail"] >= SELL_CONFIRM:
                    sell[s] = (f"rank > {KEEP_RANK}" if s in rank else "fails a rule") + f" ({SELL_CONFIRM} scans in a row)"
            if s in sell:
                h["exit_signal_date"] = d
        buy = []
        if market.get(d) in BUY_STATES:
            keep, groups = [s for s in pos if s not in sell], {}
            for s in keep:
                g = industry(s, d)
                groups[g] = groups.get(g, 0) + 1
            for s in ok:
                if len(keep) + len(buy) >= N:
                    break
                g = industry(s, d)
                if s in pos or (g and groups.get(g, 0) >= MAX_PER_GROUP):
                    continue
                buy.append(s)
                groups[g] = groups.get(g, 0) + 1
        prev = d
    for s, h in pos.items():
        px = closes(s, prev)
        trades.append({**h, "exit_date": None, "exit": px, "value": h["shares"] * px, "pnl": h["shares"] * px - h["invested"],
                       "ret": px / h["entry"] * (1 - COST) - 1, "status": "open",
                       "why": "sold at the next open: " + sell[s] if s in sell
                       else f"failing {h['nfail']} of {SELL_CONFIRM} scans" if h["nfail"] else ""})
    return {"eq": eq, "trades": trades, "moves": moves,
            "state": {"cash": cash, "pos": pos, "buy": buy, "sell": sell, "prev": prev}}


def load(c) -> tuple:
    passing = {r[0]: [] for r in c.execute("SELECT DISTINCT date FROM snapshot ORDER BY date")}
    for d, s in c.execute("SELECT date, symbol FROM snapshot WHERE n_fail=0 ORDER BY date, sys_rank"):
        passing[d].append(s)
    ind = {(s, d): g for s, d, g in c.execute("SELECT symbol, date, industry FROM snapshot")}
    return passing, dict(c.execute("SELECT date, state FROM market")), lambda s, d: ind.get((s, d))


def pack_seed(state: dict, closes) -> dict:
    """Holdings as money and buy date, not shares and price: a later split changes every adjusted price."""
    d = state["prev"]
    return {"date": d, "cash": state["cash"], "buy": state["buy"], "sell": state["sell"],
            "pos": {s: {"value": h["shares"] * closes(s, d), "entry_date": h["entry_date"], "nfail": h["nfail"]}
                    for s, h in state["pos"].items()}}


def open_seed(x: dict) -> dict:
    pos = {}
    for s, h in x["pos"].items():
        entry = float(ohlc(s).open.loc[pd.Timestamp(h["entry_date"])])
        shares = h["value"] / close_on(s, x["date"])
        pos[s] = {"symbol": s, "signal_date": None, "entry_date": h["entry_date"], "entry": entry, "shares": shares,
                  "invested": shares * entry / (1 - COST), "nfail": h["nfail"], "exit_signal_date": None}
    return {"cash": x["cash"], "pos": pos, "buy": x["buy"], "sell": x["sell"], "prev": x["date"]}


def run(c=None) -> dict:
    own = c is None
    c = c or db.connect()
    c.executescript(SCHEMA)
    passing, market, industry = load(c)
    last = list(passing)[-1]
    bars = fund_bars(pd.read_parquet(FUND_FILE), index_px(N50))
    r = simulate(passing, market, industry, fund=Fund(bars))
    for h in r["trades"]:
        h["price_date"] = f"{ohlc(h['symbol']).close.loc[:pd.Timestamp(last)].dropna().index[-1]:%Y-%m-%d}"
    E = pd.DataFrame(r["eq"])
    for col, name in (("nifty500", N500), ("nifty50", N50)):
        cl = index_px(name).close
        E[col] = [index_at(cl, d) for d in E.date]
    st = r["state"]
    P = pd.DataFrame([{"signal_date": last, "symbol": s, "side": "BUY", "reason": "top passing, free slot"} for s in st["buy"]] +
                     [{"signal_date": last, "symbol": s, "side": "SELL", "reason": w} for s, w in st["sell"].items()])
    tables = {"cashfund_equity": E, "cashfund_trades": pd.DataFrame(r["trades"]).drop(columns="nfail", errors="ignore"),
              "cashfund_pending": P, "cashfund_moves": pd.DataFrame(r["moves"])}
    out = {"as_of": last, "equity": round(E.equity.iloc[-1]), "positions": int(E.n_pos.iloc[-1]),
           "in fund": round(E.fund.iloc[-1]), "fund price date": f"{bars.index[-1]:%Y-%m-%d}"}
    if SEED.exists():
        R = pd.DataFrame(simulate(passing, market, industry, start=open_seed(json.loads(SEED.read_text())))["eq"])
        R["equity"] *= CAPITAL / R.equity.iloc[0]
        tables["running_equity"] = R[["date", "equity", "n_pos"]]
        out["already running"] = round(R.equity.iloc[-1])
    for name, df in tables.items():
        c.execute(f"DELETE FROM {name}")
        if len(df):
            df.to_sql(name, c, if_exists="append", index=False)
    c.commit()
    if own:
        c.close()
    return out


if __name__ == "__main__":
    print(run())
