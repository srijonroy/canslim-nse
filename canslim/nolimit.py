"""Experimental paper portfolios: every stock that qualifies, with no limit on how many are held.

Two run side by side (EXPERIMENTS), differing only in when they sell:
  nolimit  the main portfolio's exits
  trail    the same plus a 15% trailing stop: sold after a close 15% below the highest close since the buy, and bought
           again only once it closes above that old high (user, 2026-12-19; chosen in experiments/trailing.py)

(User, 2026-12-19: "we cannot have a hard rule on 10 ... whenever something qualifies we will include it"; the main
paper portfolio, canslim/paper.py, must stay as it is, so this one is separate and only reads the same scans.)
Same as the main portfolio: buys only in a market uptrend, sells after SELL_CONFIRM (3) failing scans in a row or at
once after a close 8% below the buy price, fills at the next open, 0.3% cost a trade, idle cash earns nothing,
Rs 10 lakh from the first stored scan. Different:
  * every stock that passes all rules is bought: no 10-stock limit, no 3-per-industry limit, no sale for rank > 30
  * size: 10% of the portfolio while 10 or fewer are held, 1/number held beyond that. When cash is short, holdings
    above that size are trimmed at the open, in proportion to their excess, to pay for the new stock.
Same arithmetic as the backtest (portfolio.Config n=unlimited, size_all=10); experiments/no_limit.py checks that the
two agree. Rebuilt from data/canslim.db on every run. Nothing is ever ordered.

usage: python -m canslim.nolimit
"""
from dataclasses import dataclass

import pandas as pd

from canslim import db
from canslim.holdings import SELL_CONFIRM, STOP
from canslim.paper import BUY_STATES, CAPITAL, COST, close_on, next_open, ohlc
from canslim.picktrack import N50, N500, index_at, index_px

FULL = 10                                     # up to this many holdings each gets 1/FULL

SCHEMA = """
CREATE TABLE IF NOT EXISTS {0}_equity(
  date TEXT PRIMARY KEY, equity REAL, cash REAL, n_pos INTEGER, n_pass INTEGER, market TEXT, nifty500 REAL, nifty50 REAL);
CREATE TABLE IF NOT EXISTS {0}_trades(
  symbol TEXT, signal_date TEXT, entry_date TEXT, entry REAL, shares REAL, invested REAL, trimmed REAL,
  exit_signal_date TEXT, exit_date TEXT, exit REAL, value REAL, pnl REAL, ret REAL, why TEXT, status TEXT,
  price_date TEXT, sell_below REAL);
CREATE TABLE IF NOT EXISTS {0}_pending(signal_date TEXT, symbol TEXT, side TEXT, reason TEXT);
"""


@dataclass(frozen=True)
class Exits:
    """When a holding is sold; every signal is taken at the close and filled at the next open."""
    stop: float = STOP              # close this far below the buy price (0 = off)
    confirm: int = SELL_CONFIRM     # failing scans in a row (0 = a failed rule never sells)
    trail: float = 0.0              # close this far below the highest close since the buy (0 = off)
    trail_after: float = 0.0        # the trailing stop starts once that highest close is this far above the buy price
    wait_high: bool = False         # after a trailing-stop sale: no new buy until the stock closes above its old high


EXPERIMENTS = {"nolimit": Exits(), "trail": Exits(trail=0.15, wait_high=True)}     # table prefix -> exits


def sell_below(h: dict, ex: Exits) -> float:
    """The close at or below which this holding is sold tonight."""
    on = ex.trail and h["peak"] >= h["entry"] * (1 + ex.trail_after)
    return max(h["entry"] * (1 - ex.stop) if ex.stop else 0.0, h["peak"] * (1 - ex.trail) if on else 0.0)


def simulate(passing: dict, market: dict, opens=next_open, closes=close_on,
             ex: Exits = Exits()) -> tuple[list, list, list, dict]:
    """passing: {scan date: [symbols that pass every rule, best rank first]}; market: {scan date: state}.
    Returns (equity rows, trades, symbols to buy, {symbol to sell: why}) - the last two fill at the next open."""
    cash, pos, trades, eq = CAPITAL, {}, [], []
    buy, sell, prev, old_high = [], {}, None, {}
    for d, ok in passing.items():
        day = pd.Timestamp(d)

        def fill(s):                                       # open of the first trading day after the last scan, if <= d
            f = opens(s, prev)
            return f if f and f[0] <= day else None
        if prev is not None:
            for s in list(sell):
                if not (f := fill(s)):
                    continue                                 # no trade yet: tried again at the next scan
                h = pos.pop(s)
                got = h["shares"] * f[1] * (1 - COST)
                cash += got
                trades.append({**h, "exit_date": f"{f[0]:%Y-%m-%d}", "exit": f[1], "value": got,
                               "pnl": got + h["trimmed"] - h["invested"],
                               "ret": f[1] / h["entry"] * (1 - COST) ** 2 - 1, "why": sell.pop(s), "status": "closed"})
            new = {s: f for s in buy if s not in pos and (f := fill(s))}
            if new:
                equity = cash + sum(h["shares"] * closes(s, prev) for s, h in pos.items())
                slot = equity / max(FULL, len(pos) + len(new))
                need = (len(new) * slot - cash) / (1 - COST)
                if need > 0:
                    over = {s: (x, f[1]) for s, h in pos.items() if s not in sell and (f := fill(s))
                            and (x := h["shares"] * f[1] - slot) > 0}
                    total = sum(x for x, _ in over.values())
                    part = min(1.0, need / total) if total else 0.0
                    for s, (x, price) in over.items():
                        pos[s]["shares"] -= x * part / price
                        pos[s]["trimmed"] += x * part * (1 - COST)
                        cash += x * part * (1 - COST)
                for s, f in new.items():
                    if cash < slot * 0.5:
                        continue
                    spend = min(slot, cash)
                    pos[s] = {"symbol": s, "signal_date": prev, "entry_date": f"{f[0]:%Y-%m-%d}", "entry": f[1],
                              "shares": spend * (1 - COST) / f[1], "invested": spend, "trimmed": 0.0, "nfail": 0,
                              "exit_signal_date": None, "peak": f[1]}
                    cash -= spend
        eq.append({"date": d, "equity": cash + sum(h["shares"] * closes(s, d) for s, h in pos.items()), "cash": cash,
                   "n_pos": len(pos), "n_pass": len(ok), "market": market.get(d)})
        good = set(ok)
        for s, h in pos.items():
            if s in sell:
                continue
            px = closes(s, d)
            h["peak"] = max(h["peak"], px)
            if ex.stop and px <= h["entry"] * (1 - ex.stop):
                sell[s] = f"{ex.stop:.0%} stop"
            elif ex.trail and h["peak"] >= h["entry"] * (1 + ex.trail_after) and px <= h["peak"] * (1 - ex.trail):
                sell[s] = f"{ex.trail:.0%} trailing stop"
                if ex.wait_high:
                    old_high[s] = h["peak"]
            else:
                h["nfail"] = 0 if s in good else h["nfail"] + 1
                if ex.confirm and h["nfail"] >= ex.confirm:
                    sell[s] = f"fails a rule ({ex.confirm} scans in a row)"
            if s in sell:
                h["exit_signal_date"] = d
        for s in [x for x in old_high if closes(x, d) > old_high[x]]:
            del old_high[s]
        buy = [s for s in ok if s not in pos and s not in old_high] if market.get(d) in BUY_STATES else []
        prev = d
    for s, h in pos.items():
        px = closes(s, prev)
        trades.append({**h, "exit_date": None, "exit": px, "value": h["shares"] * px,
                       "pnl": h["shares"] * px + h["trimmed"] - h["invested"], "ret": px / h["entry"] * (1 - COST) - 1,
                       "why": "sold at the next open: " + sell[s] if s in sell
                       else f"failing {h['nfail']} of {ex.confirm} scans" if h["nfail"] and ex.confirm else "", "status": "open"})
    return eq, trades, buy, sell


def load(c) -> tuple[dict, dict]:
    passing = {r[0]: [] for r in c.execute("SELECT DISTINCT date FROM snapshot ORDER BY date")}
    for d, s in c.execute("SELECT date, symbol FROM snapshot WHERE n_fail=0 ORDER BY date, sys_rank"):
        passing[d].append(s)
    return passing, dict(c.execute("SELECT date, state FROM market"))


def store(c, prefix: str, ex: Exits, passing: dict, market: dict) -> dict:
    c.executescript(SCHEMA.format(prefix))
    if "sell_below" not in [r[1] for r in c.execute(f"PRAGMA table_info({prefix}_trades)")]:
        c.execute(f"ALTER TABLE {prefix}_trades ADD COLUMN sell_below REAL")
    eq, trades, buy, sell = simulate(passing, market, ex=ex)
    last = list(passing)[-1] if passing else None
    for h in trades:
        h["sell_below"] = sell_below(h, ex) if h["status"] == "open" else None
        # a stock moved to another NSE series stops getting prices
        h["price_date"] = f"{ohlc(h['symbol']).close.loc[:pd.Timestamp(last)].dropna().index[-1]:%Y-%m-%d}"
    E, T = pd.DataFrame(eq), pd.DataFrame(trades).drop(columns=["nfail", "peak"], errors="ignore")
    if len(E):
        for col, name in (("nifty500", N500), ("nifty50", N50)):
            cl = index_px(name).close
            E[col] = [index_at(cl, d) for d in E.date]
    P = pd.DataFrame([{"signal_date": last, "symbol": s, "side": "BUY", "reason": "passes every rule"} for s in buy] +
                     [{"signal_date": last, "symbol": s, "side": "SELL", "reason": w} for s, w in sell.items()])
    for name, df in (("equity", E), ("trades", T), ("pending", P)):
        c.execute(f"DELETE FROM {prefix}_{name}")
        if len(df):
            df.to_sql(f"{prefix}_{name}", c, if_exists="append", index=False)
    c.commit()
    return {"as_of": last, "equity": round(eq[-1]["equity"]) if eq else None,
            "positions": eq[-1]["n_pos"] if eq else 0, "closed": sum(t["status"] == "closed" for t in trades),
            "buy": buy, "sell": list(sell)}


def run(c=None) -> dict:
    own = c is None
    c = c or db.connect()
    passing, market = load(c)
    out = {name: store(c, name, ex, passing, market) for name, ex in EXPERIMENTS.items()}
    if own:
        c.close()
    return out


if __name__ == "__main__":
    print(run())
