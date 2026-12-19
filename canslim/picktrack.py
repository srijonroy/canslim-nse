"""Picks portfolio: holds exactly the CAN SLIM list, nothing else, to show how the picks themselves perform.

(User, 2026-12-19: the paper portfolio with sell rules drifts away from the list, so it doesn't show the picks.)
  * a stock that joins the list is bought, a stock that leaves it is sold, both at the NEXT trading day's open
    (the list is only known after the close), whatever the market state
  * each new stock gets 1/10 of the portfolio; if there is too little cash, the positions above 1/10 are trimmed to
    pay for it, so every pick counts about equally; 0.3% cost on every trade; idle cash earns nothing;
    Rs 10,00,000 notional; prices adjusted for splits and bonuses
  * second table: every stock ever on the list, from the open after its first listing until today, whether or not it
    is still on the list, next to the Nifty 500 from the same open
Rebuilt from data/canslim.db on every run. The paper portfolio with the tested sell rules (canslim/paper.py) is
separate and unchanged. Nothing is ever ordered.

usage: python -m canslim.picktrack
"""
import pandas as pd

from canslim import db
from canslim.paper import CAPITAL, COST, N, close_on, next_open, ohlc

SCHEMA = """
CREATE TABLE IF NOT EXISTS picks_equity(
  date TEXT PRIMARY KEY, equity REAL, cash REAL, n_pos INTEGER, n_list INTEGER, nifty500 REAL, nifty50 REAL);
CREATE TABLE IF NOT EXISTS picks_trades(
  symbol TEXT, listed TEXT, entry_date TEXT, entry REAL, shares REAL, invested REAL, left_list TEXT, exit_date TEXT,
  exit REAL, value REAL, trimmed REAL, pnl REAL, ret REAL, status TEXT, nifty500 REAL);
CREATE TABLE IF NOT EXISTS picks_stats(
  symbol TEXT PRIMARY KEY, first_listed TEXT, buy_date TEXT, buy_price REAL, close REAL, ret REAL, nifty500 REAL,
  excess REAL, scans_on_list INTEGER, last_listed TEXT, on_list INTEGER, price_date TEXT);
"""
N500, N50 = "NIFTY500", "NIFTY50"


def index_px(name: str) -> pd.DataFrame:
    from canslim.holdings import PRICES
    x = pd.read_parquet(PRICES / f"NSE_{name}-INDEX.parquet")
    x.index = pd.to_datetime(x.index)
    return x


def index_at(x: pd.Series, d) -> float:
    """Index value on d, or the last one before it if that day's bar is missing."""
    return float(x.loc[:pd.Timestamp(d)].dropna().iloc[-1])


def simulate(lists: dict, opens=next_open, closes=close_on) -> tuple[list, list, dict]:
    """lists: {scan date: [symbols in rank order]}. Returns (equity rows, trades, pending {symbol: 'BUY'|'SELL'})."""
    cash, pos, trades, eq, prev = CAPITAL, {}, [], [], None
    for d, want in lists.items():
        if prev is not None:
            target = lists[prev]                        # what the list said at the last close
            for s in [x for x in pos if x not in target]:
                f = opens(s, prev)
                if not f or f[0] > pd.Timestamp(d):
                    continue                             # not traded yet: tried again at the next scan
                h = pos.pop(s)
                got = h["shares"] * f[1] * (1 - COST)
                cash += got
                trades.append({**h, "left_list": prev, "exit_date": f"{f[0]:%Y-%m-%d}", "exit": f[1], "value": got,
                               "pnl": got + h["trimmed"] - h["invested"],
                               "ret": f[1] / h["entry"] * (1 - COST) ** 2 - 1, "status": "closed"})
            fills = {s: f for s in target if s not in pos and (f := opens(s, prev)) and f[0] <= pd.Timestamp(d)}
            if fills:
                equity = cash + sum(h["shares"] * closes(s, prev) for s, h in pos.items())
                slot = equity / N
                short = slot * len(fills) - cash
                if short > 0:                                # trim what stands above 1/10, in proportion to the excess
                    over = {s: (x, f[1]) for s, h in pos.items() if (f := opens(s, prev)) and f[0] <= pd.Timestamp(d)
                            and (x := h["shares"] * f[1] - slot) > 0}
                    part = min(1.0, short / (1 - COST) / total) if (total := sum(x for x, _ in over.values())) else 0
                    for s, (x, price) in over.items():
                        pos[s]["shares"] -= x * part / price
                        pos[s]["trimmed"] += x * part * (1 - COST)
                        cash += x * part * (1 - COST)
                spend = min(slot, cash / len(fills))
                for s, f in fills.items():
                    pos[s] = {"symbol": s, "listed": prev, "entry_date": f"{f[0]:%Y-%m-%d}", "entry": f[1],
                              "shares": spend * (1 - COST) / f[1], "invested": spend, "trimmed": 0.0}
                    cash -= spend
        value = cash + sum(h["shares"] * closes(s, d) for s, h in pos.items())
        eq.append({"date": d, "equity": value, "cash": cash, "n_pos": len(pos), "n_list": len(want)})
        prev = d
    for s, h in pos.items():
        px = closes(s, prev)
        trades.append({**h, "left_list": None, "exit_date": None, "exit": px, "value": h["shares"] * px,
                       "pnl": h["shares"] * px + h["trimmed"] - h["invested"], "ret": px / h["entry"] * (1 - COST) - 1,
                       "status": "open"})
    now = lists[prev] if prev else []
    pending = {**{s: "SELL" for s in pos if s not in now}, **{s: "BUY" for s in now if s not in pos}}
    return eq, trades, pending


def stats(lists: dict) -> pd.DataFrame:
    """Every stock ever listed: return from the open after its first listing to the last scan, held throughout."""
    days = list(lists)
    n500, rows = index_px(N500), []
    for s in dict.fromkeys(x for d in days for x in lists[d]):
        on = [d for d in days if s in lists[d]]
        f = next_open(s, on[0])
        if not f or f[0] > pd.Timestamp(days[-1]):
            continue                                      # listed at the last scan only: nothing to measure yet
        # a stock moved to another NSE series stops getting prices: compare with the index up to its last price only
        c = ohlc(s).close.loc[:pd.Timestamp(days[-1])].dropna()
        px, at = float(c.iloc[-1]), c.index[-1]
        r, i = px / f[1] - 1, index_at(n500.close, at) / index_at(n500.open, f[0]) - 1
        rows.append({"symbol": s, "first_listed": on[0], "buy_date": f"{f[0]:%Y-%m-%d}", "buy_price": f[1], "close": px,
                     "ret": r, "nifty500": i, "excess": r - i, "scans_on_list": len(on), "last_listed": on[-1],
                     "on_list": int(s in lists[days[-1]]), "price_date": f"{at:%Y-%m-%d}"})
    return pd.DataFrame(rows)


def load_lists(c) -> dict:
    out = {r[0]: [] for r in c.execute("SELECT DISTINCT date FROM snapshot ORDER BY date")}
    for d, s in c.execute("SELECT date, symbol FROM picks WHERE list='canslim' ORDER BY date, rank"):
        out.setdefault(d, []).append(s)
    return dict(sorted(out.items()))


def run(c=None) -> dict:
    own = c is None
    c = c or db.connect()
    c.executescript(SCHEMA)
    if "nifty500" not in [r[1] for r in c.execute("PRAGMA table_info(picks_trades)")]:
        c.execute("ALTER TABLE picks_trades ADD COLUMN nifty500 REAL")
    if "price_date" not in [r[1] for r in c.execute("PRAGMA table_info(picks_stats)")]:
        c.execute("ALTER TABLE picks_stats ADD COLUMN price_date TEXT")
    lists = load_lists(c)
    eq, trades, pending = simulate(lists)
    E, T, S = pd.DataFrame(eq), pd.DataFrame(trades), stats(lists)
    if len(E):
        for col, name in (("nifty500", N500), ("nifty50", N50)):
            cl = index_px(name).close
            E[col] = [float(cl.loc[:pd.Timestamp(d)].iloc[-1]) for d in E.date]
    if len(T):                                            # the index over each trade's own days, open to open / last close
        x = index_px(N500)
        end = index_at(x.close, E.date.iloc[-1])
        T["nifty500"] = [(end if pd.isna(b) else index_at(x.open, b)) / index_at(x.open, a) - 1
                         for a, b in zip(T.entry_date, T.exit_date)]
    for name, df in (("picks_equity", E), ("picks_trades", T), ("picks_stats", S)):
        c.execute(f"DELETE FROM {name}")
        if len(df):
            df.to_sql(name, c, if_exists="append", index=False)
    c.commit()
    if own:
        c.close()
    return {"as_of": E.date.iloc[-1] if len(E) else None, "equity": round(E.equity.iloc[-1]) if len(E) else None,
            "positions": int((T.status == "open").sum()) if len(T) else 0, "stocks_ever": len(S), "pending": pending}


if __name__ == "__main__":
    print(run())
