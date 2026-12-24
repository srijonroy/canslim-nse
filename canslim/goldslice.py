"""Paper portfolio "80% system + 20% gold": 80% follows "Our picks + gap-ups + gold" (canslim/gapgold.py), 20% always sits in GOLDBEES.
Fourth view on the app's Paper portfolio page (user, 2026-12-23).

  system part  a smaller copy of gapgold: the same stocks, buys and sells, so it has no picks of its own
  gold part    bought at the first open; not touched when a stock needs money (gapgold's own spare cash in gold is separate)
  reset        once a year: decided after the first scan of the year, done at the next open. 0.3% on what the system part sells or
               buys, 0.1% on the gold. The system part's side is counted at the evening's close, not at each stock's open
Test: studies/grid/goldslice.py WORKDIR live, which uses simulate() from here.
Everything up to START is a replay. Runs after gapgold and is rebuilt from its table on every run. Nothing is ever ordered.

usage: python -m canslim.goldslice
"""
import pandas as pd

from canslim import db
from canslim.cashfund import FUND_COST, Fund
from canslim.momgold import GOLD_FILE
from canslim.paper import CAPITAL, COST
from canslim.pickgold import gold_bars

START, SHARE = "2026-12-22", 0.2          # START: last scan before this portfolio existed

SCHEMA = """
CREATE TABLE IF NOT EXISTS goldslice_equity(
  date TEXT PRIMARY KEY, equity REAL, system REAL, gold REAL, cash REAL, nifty500 REAL, nifty50 REAL);
CREATE TABLE IF NOT EXISTS goldslice_moves(date TEXT, price REAL, units REAL, amount REAL, from_system REAL);
CREATE TABLE IF NOT EXISTS goldslice_pending(signal_date TEXT, to_gold REAL);
"""


def simulate(system: pd.Series, fund: Fund, capital=CAPITAL, share=SHARE, cost=COST) -> dict:
    """system: value of the system portfolio on each scan date ('YYYY-MM-DD'). Returns eq (a row per scan), moves (the gold trades;
    amount > 0 = gold bought, from_system = the part of it paid by the system) and due (rupees to move into gold at the next open, or None)."""
    a, cash, units, prev, due = capital * (1 - share), capital * share, 0.0, None, True
    eq, moves = [], []
    for d, v in system.items():
        if prev is not None:
            t = fund.next(prev) if due else None
            if t and t[0] <= pd.Timestamp(d):
                have = units * t[1]
                move = (a + cash + have) * share - have
                pay = move - cash                            # < 0: the system part gets money
                a -= pay / (1 - cost) if pay > 0 else pay * (1 - cost) * ((1 - fund.cost) if move < 0 else 1)
                units += move * ((1 - fund.cost) if move > 0 else 1) / t[1]
                moves.append({"date": f"{t[0]:%Y-%m-%d}", "price": t[1], "units": move / t[1], "amount": move, "from_system": pay})
                cash, due = 0.0, False
            a *= v / system[prev]
            due = due or d[:4] != prev[:4]
        g = units * fund.close(d) if units else 0.0
        eq.append({"date": d, "equity": a + g + cash, "system": a, "gold": g, "cash": cash})
        prev = d
    e = eq[-1]
    return {"eq": eq, "moves": moves, "due": e["equity"] * share - e["gold"] if due else None}


def run(c=None) -> dict:
    own, c = c is None, c or db.connect()
    c.executescript(SCHEMA)
    S = pd.read_sql("SELECT date, unit, nifty500, nifty50 FROM gapgold_equity ORDER BY date", c)          # unit: added money is no profit
    bars = gold_bars(pd.read_parquet(GOLD_FILE))
    r = simulate(S.set_index("date").unit * CAPITAL, Fund(bars))
    E = pd.DataFrame(r["eq"]).assign(nifty500=S.nifty500, nifty50=S.nifty50)
    last = E.date.iloc[-1]
    P = pd.DataFrame([] if r["due"] is None else [{"signal_date": last, "to_gold": r["due"]}])
    for name, df in (("equity", E), ("moves", pd.DataFrame(r["moves"])), ("pending", P)):
        c.execute(f"DELETE FROM goldslice_{name}")
        if len(df):
            df.to_sql(f"goldslice_{name}", c, if_exists="append", index=False)
    c.commit()
    if own:
        c.close()
    return {"as_of": last, "equity": round(E.equity.iloc[-1]), "gold slice": round(E.gold.iloc[-1]),
            "reset at next open": r["due"] is not None, "gold price date": f"{bars.index[-1]:%Y-%m-%d}"}


if __name__ == "__main__":
    print(run())
