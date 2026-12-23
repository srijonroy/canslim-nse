"""Paper portfolio "Our picks + gold": the main portfolio's rules, with the idle cash parked in GOLDBEES (a gold fund).

(User, 2026-12-20: our system's picks are better than the momentum stocks. Study: studies/better_system/own_gold.py,
plan data/tune/better-system/PLAN8.md.) Same scans, same code as canslim/cashfund.py; only the fund differs:
  * all spare cash goes into GOLDBEES the next morning; just enough is sold when a stock is bought
  * price: the fund's own open, 0.1% a trade; units bought on the previous trading day can't pay for a stock yet
The scans still carry the old 3-year growth figures (see PROJECT.md), exactly like the main portfolio.
Rebuilt from data/canslim.db on every run. Nothing is ever ordered. momgold.update_gold fetches the gold prices.

usage: python -m canslim.pickgold
"""
import pandas as pd

from canslim import db
from canslim.cashfund import Fund, load, simulate
from canslim.data import adjust
from canslim.momgold import GOLD, GOLD_FILE
from canslim.paper import ohlc
from canslim.picktrack import N50, N500, index_at, index_px

SCHEMA = """
CREATE TABLE IF NOT EXISTS pickgold_equity(
  date TEXT PRIMARY KEY, equity REAL, cash REAL, fund REAL, n_pos INTEGER, market TEXT, nifty500 REAL, nifty50 REAL);
CREATE TABLE IF NOT EXISTS pickgold_trades(
  symbol TEXT, signal_date TEXT, entry_date TEXT, entry REAL, shares REAL, invested REAL, exit_signal_date TEXT,
  exit_date TEXT, exit REAL, value REAL, pnl REAL, ret REAL, why TEXT, status TEXT, price_date TEXT);
CREATE TABLE IF NOT EXISTS pickgold_pending(signal_date TEXT, symbol TEXT, side TEXT, reason TEXT);
CREATE TABLE IF NOT EXISTS pickgold_moves(date TEXT, side TEXT, units REAL, price REAL, amount REAL);
"""


def gold_bars(g: pd.DataFrame) -> pd.DataFrame:
    """fill = the morning's open, or the last close when there is none (some files print 0, which would look like a split)."""
    g = g[~g.index.duplicated()].sort_index()
    g = adjust(g.assign(open=g["open"].where(g["open"] > 0).fillna(g["close"].shift()).fillna(g["close"])))
    return pd.DataFrame({"fill": g["open"], "close": g["close"]})


def run(c=None) -> dict:
    own = c is None
    c = c or db.connect()
    c.executescript(SCHEMA)
    passing, market, industry = load(c)
    last = list(passing)[-1]
    bars = gold_bars(pd.read_parquet(GOLD_FILE))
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
    for name, df in {"pickgold_equity": E, "pickgold_pending": P, "pickgold_moves": pd.DataFrame(r["moves"]),
                     "pickgold_trades": pd.DataFrame(r["trades"]).drop(columns="nfail", errors="ignore")}.items():
        c.execute(f"DELETE FROM {name}")
        if len(df):
            df.to_sql(name, c, if_exists="append", index=False)
    c.commit()
    if own:
        c.close()
    return {"as_of": last, "equity": round(E.equity.iloc[-1]), "positions": int(E.n_pos.iloc[-1]),
            f"in {GOLD}": round(E.fund.iloc[-1]), "gold price date": f"{bars.index[-1]:%Y-%m-%d}"}


if __name__ == "__main__":
    print(run())
