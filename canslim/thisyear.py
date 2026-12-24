"""Paper portfolio view "This year": our system (canslim/paper.py, same simulate()) as if started with Rs 10,00,000 on 1 January 2026.

Asked for by the user on 2026-12-24. The app's own scans begin on 30 Sep 2026, so the days before that come from the daily backtest
data (data/cache/build_daily.pkl: same rules, prices and result dates as the live scan), saved once by `lists` in LISTS.
From LIVE on it reads the stored scans, so the nightly run extends it. Signals at the close, trades at the next open, 0.3% a side.
A stock the rules pick is always bought with a full slot; what is missing is new money (user, 2026-12-24): `added` = money put in so far,
`unit` = what one rupee became. Both indices are measured from the last close of 2025. Rebuilt from scratch on every run. Nothing is ever ordered.

usage: python -m canslim.thisyear          rebuild the portfolio
       python -m canslim.thisyear lists    save the lists before LIVE again (loads the 1.2 GB backtest file)
"""
import sys

import pandas as pd

from canslim import db, paper

START, LIVE, BASE = "2026-01-01", "2026-09-30", "2025-12-31"
LISTS = paper.PRICES.parent / "history" / "lists_2026.parquet"
SCHEMA = """
CREATE TABLE IF NOT EXISTS thisyear_trades(
  symbol TEXT, signal_date TEXT, entry_date TEXT, entry REAL, shares REAL, exit_signal_date TEXT, exit_date TEXT,
  exit REAL, ret REAL, why TEXT, status TEXT, invested REAL, value REAL, pnl REAL);
CREATE TABLE IF NOT EXISTS thisyear_equity(
  date TEXT PRIMARY KEY, equity REAL, cash REAL, invested REAL, n_pos INTEGER, market TEXT, nifty500 REAL, nifty50 REAL,
  added REAL, unit REAL);
CREATE TABLE IF NOT EXISTS thisyear_pending(signal_date TEXT, symbol TEXT, side TEXT, reason TEXT);
"""


def save_lists() -> pd.DataFrame:
    """Every day of the year: the stocks passing all rules, best first, and the market state. One row with no symbol = none passed."""
    from canslim import data
    from canslim.exp import Ctx
    from canslim.system import market_state
    ctx = Ctx(daily=True)
    sc = ctx.score.loc[START:]
    state = market_state(data.panels())
    rows = []
    for d, v in sc.iterrows():
        s = v.dropna().sort_values(ascending=False, kind="stable")
        day, st = f"{d:%Y-%m-%d}", state.loc[:d].iloc[-1]
        rows += [(day, st, x, i, ctx.lab.ind.get(x)) for i, x in enumerate(s.index, 1)] or [(day, st, None, None, None)]
    T = pd.DataFrame(rows, columns=["date", "market", "symbol", "sys_rank", "industry"])
    T.to_parquet(LISTS, index=False)
    return T


def inputs(c):
    """(dates, market state per day, passing stocks per day): the saved lists before LIVE, the stored scans from then on."""
    L = pd.read_parquet(LISTS)
    L = L[(L.date >= START) & (L.date < LIVE)]
    market = dict(L[["date", "market"]].drop_duplicates().itertuples(index=False))
    snaps = {d: g.dropna(subset=["symbol"]).set_index("symbol").assign(n_fail=0) for d, g in L.groupby("date")}
    market.update(c.execute("SELECT date, state FROM market WHERE date>=?", (LIVE,)).fetchall())
    S = pd.read_sql_query("SELECT date, symbol, sys_rank, n_fail, industry FROM snapshot WHERE date>=?", c, params=[LIVE])
    snaps.update({d: g.set_index("symbol") for d, g in S.groupby("date")})
    return sorted(snaps), market, snaps


def index_close(name: str) -> pd.Series:
    s = pd.read_parquet(paper.PRICES / f"NSE_{name}-INDEX.parquet")["close"]
    s.index = pd.to_datetime(s.index)
    return s.sort_index()


def run(c=None) -> dict:
    own = c is None
    c = c or db.connect()
    c.executescript(SCHEMA)
    db.add_columns(c, "thisyear_equity", "added", "unit")
    dates, market, snaps = inputs(c)
    r = paper.simulate(dates, market, snaps.get, {}, top_from=START)
    T = pd.DataFrame(r["trades"], columns=["symbol", "signal_date", "entry_date", "entry", "shares", "exit_signal_date", "exit_date", "exit", "ret", "why", "status"])
    before = T.exit_signal_date.fillna(LIVE) < LIVE                  # the saved lists only hold stocks that pass, not why the others fail
    T.loc[before, "why"] = T.why[before].str.replace("left the universe", "off the list", regex=False)
    T["invested"] = T.shares * T.entry / (1 - paper.COST)
    T["value"] = T.shares * T.exit * (1 - paper.COST * (T.status == "closed"))
    T["pnl"] = T.value - T.invested
    E = pd.DataFrame(r["eq"])[["date", "equity", "cash", "invested", "n_pos", "market", "added", "unit"]]
    first = {"date": BASE, "equity": paper.CAPITAL, "cash": paper.CAPITAL, "invested": 0.0, "n_pos": 0, "market": None, "added": paper.CAPITAL, "unit": 1.0}
    E = pd.concat([pd.DataFrame([first]), E], ignore_index=True)
    for col, name in (("nifty500", "NIFTY500"), ("nifty50", "NIFTY50")):
        ix = index_close(name)
        E[col] = [float(ix.loc[:pd.Timestamp(d)].iloc[-1]) for d in E.date]
    P = pd.DataFrame([(dates[-1], s, "BUY", "top passing, free slot") for s in r["buy"]] + [(dates[-1], s, "SELL", w) for s, w in r["sell"].items()],
                     columns=["signal_date", "symbol", "side", "reason"])
    for name, df in (("trades", T), ("equity", E), ("pending", P)):
        c.execute(f"DELETE FROM thisyear_{name}")
        if len(df):
            df.to_sql(f"thisyear_{name}", c, if_exists="append", index=False)
    c.commit()
    e = E.iloc[-1]
    if own:
        c.close()
    return {"as_of": e.date, "equity": round(e.equity), "since 1 Jan": f"{e.unit - 1:+.1%}", "money put in": round(e.added), "positions": int(e.n_pos), "closed": int((T.status == "closed").sum()), "pending": len(P)}


if __name__ == "__main__":
    if "lists" in sys.argv:
        L_ = save_lists()
        print(f"saved {L_.date.nunique()} days, {L_.date.min()} to {L_.date.max()}, {L_.symbol.notna().sum()} rows")
    else:
        print(run())
