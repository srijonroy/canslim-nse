"""Paper portfolio "Our picks + gap-ups + gold": the main 10-stock rules, empty slots filled with earnings gap-ups, spare cash in
GOLDBEES. Third view on the app's Paper portfolio page (user, 2026-12-23).

Test: studies/gold_gaps/test.py, plan data/tune/better-system/PLAN9.md. Uses gapfill.simulate, the same code as the test, on the
stored scans. The nightly run stores each gap-up with the date it was found (gap_signals); one found late is never bought.
gapkeep_* tables: the user's version, shown beside it: gap-ups are never sold to make room, new money is added instead.
From scan paper.TOP_FROM on, new money pays for a picked stock when the money runs out (`added`, `unit`).
Everything up to START is a replay. Rebuilt from data/canslim.db on every run. Nothing is ever ordered.

usage: python -m canslim.gapgold
"""
import pandas as pd

from canslim import db, gapfill
from canslim.cashfund import Fund, load
from canslim.momgold import GOLD_FILE
from canslim.paper import TOP_FROM, ohlc
from canslim.pickgold import gold_bars
from canslim.picktrack import N50, N500, index_at, index_px

START = "2026-12-22"                      # last scan before this portfolio existed

SCHEMA = """
CREATE TABLE IF NOT EXISTS gapgold_equity(
  date TEXT PRIMARY KEY, equity REAL, cash REAL, gold REAL, n_pos INTEGER, n_gap INTEGER, market TEXT, nifty500 REAL, nifty50 REAL,
  added REAL, unit REAL);
CREATE TABLE IF NOT EXISTS gapgold_trades(
  symbol TEXT, kind TEXT, bought_as TEXT, signal_date TEXT, entry_date TEXT, entry REAL, shares REAL, invested REAL,
  exit_signal_date TEXT, exit_date TEXT, exit REAL, value REAL, pnl REAL, ret REAL, why TEXT, status TEXT, price_date TEXT);
CREATE TABLE IF NOT EXISTS gapgold_pending(signal_date TEXT, symbol TEXT, side TEXT, reason TEXT);
CREATE TABLE IF NOT EXISTS gapkeep_equity(
  date TEXT PRIMARY KEY, equity REAL, cash REAL, gold REAL, n_pos INTEGER, n_gap INTEGER, market TEXT, nifty500 REAL, nifty50 REAL,
  added REAL, unit REAL);
CREATE TABLE IF NOT EXISTS gapkeep_trades(
  symbol TEXT, kind TEXT, bought_as TEXT, signal_date TEXT, entry_date TEXT, entry REAL, shares REAL, invested REAL,
  exit_signal_date TEXT, exit_date TEXT, exit REAL, value REAL, pnl REAL, ret REAL, why TEXT, status TEXT, price_date TEXT);
CREATE TABLE IF NOT EXISTS gapkeep_pending(signal_date TEXT, symbol TEXT, side TEXT, reason TEXT);
"""


def run(c=None) -> dict:
    own = c is None
    c = c or db.connect()
    c.executescript(gapfill.SCHEMA + SCHEMA)
    db.add_columns(c, "gapgold_equity", "added", "unit")
    passing, market, industry = load(c)
    last = list(passing)[-1]
    gaps, ind = {}, {}
    for d, s, g, found in c.execute("SELECT date, symbol, industry, found FROM gap_signals ORDER BY date, rs DESC, symbol"):
        ind[s] = g
        if found == d:
            gaps.setdefault(d, []).append(s)
    bars = gold_bars(pd.read_parquet(GOLD_FILE))
    fund, bench, out = Fund(bars), {}, {}
    for col, name in (("nifty500", N500), ("nifty50", N50)):
        cl = index_px(name).close
        bench[col] = [index_at(cl, d) for d in passing]
    for kind, keep in (("gapgold", False), ("gapkeep", True)):
        r = gapfill.simulate(passing, market, lambda s, d: industry(s, d) or ind.get(s), gaps, fund=fund, add_money=keep, top_from=None if keep else TOP_FROM)
        for h in r["trades"]:
            h["price_date"] = f"{ohlc(h['symbol']).close.loc[:pd.Timestamp(last)].dropna().index[-1]:%Y-%m-%d}"
        E = pd.DataFrame(r["eq"]).rename(columns={"fund": "gold"}).assign(**bench)
        P = pd.DataFrame([{"signal_date": last, "symbol": s, "side": "BUY", "reason": k} for s, k in r["buy"]] +
                         [{"signal_date": last, "symbol": s, "side": "SELL", "reason": w} for s, w in r["sell"].items()])
        T = pd.DataFrame(r["trades"]).drop(columns=["nfail", "peak"], errors="ignore")
        for name, df in (("equity", E), ("trades", T), ("pending", P)):
            c.execute(f"DELETE FROM {kind}_{name}")
            if len(df):
                df.to_sql(f"{kind}_{name}", c, if_exists="append", index=False)
        now = {"equity": round(E.equity.iloc[-1]), "positions": int(E.n_pos.iloc[-1]), "gap-ups held": int(E.n_gap.iloc[-1]),
               "in gold": round(E.gold.iloc[-1]), "pending": len(P)}
        if keep:
            out["gap-ups kept"] = now
        else:
            out = {"as_of": last, **now, "gold price date": f"{bars.index[-1]:%Y-%m-%d}"}
    c.commit()
    if own:
        c.close()
    return out


if __name__ == "__main__":
    print(run())
