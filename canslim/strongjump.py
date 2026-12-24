"""Paper portfolio "Strong results jumps first": Our picks + gap-ups + gold with one more rule. Started with Rs 10 lakh on 1 January 2026.
Sixth system on the side-by-side page (user, 2026-12-24: "is there a way to identify momentum", then "yes sir").

The extra rule: a results gap-up in a stock that was already among the strongest 20% the evening before is bought at the next open, before the
list's new stocks. If all 10 slots are taken, the holding with the smallest gain since it was bought is sold for it. Everything else is as in
canslim/gapgold.py: gapfill.simulate with `strong`.
Test: studies/recheck/momentum_signs.py, strong_gaps.py, strong_gaps_break.py, strong_gaps_live.py, data/tune/better-system/PLAN16.md.
A stock's strength on the evening before (its rank among liquid stocks, 0 to 1) is stored once in strongjump_strength and never rewritten.
Gap-ups before thisyear.LIVE are newmix.GAPS, later ones the stored gap_signals, only if found the same evening. Everything up to BUILT was
worked out afterwards. Rebuilt on every run. Nothing is ever ordered.

usage: python -m canslim.strongjump
"""
import pandas as pd

from canslim import db, gapfill, newmix, thisyear
from canslim.paper import CAPITAL

BUILT, STRONG = "2026-12-23", 0.8
SCHEMA = """
CREATE TABLE IF NOT EXISTS strongjump_strength(date TEXT, symbol TEXT, before REAL, PRIMARY KEY(date, symbol));
CREATE TABLE IF NOT EXISTS strongjump_equity(
  date TEXT PRIMARY KEY, equity REAL, cash REAL, gold REAL, n_pos INTEGER, n_gap INTEGER, market TEXT, nifty500 REAL, nifty50 REAL,
  added REAL, unit REAL);
CREATE TABLE IF NOT EXISTS strongjump_trades(
  symbol TEXT, kind TEXT, bought_as TEXT, signal_date TEXT, entry_date TEXT, entry REAL, shares REAL, invested REAL,
  exit_signal_date TEXT, exit_date TEXT, exit REAL, value REAL, pnl REAL, ret REAL, why TEXT, status TEXT);
CREATE TABLE IF NOT EXISTS strongjump_pending(signal_date TEXT, symbol TEXT, side TEXT, reason TEXT);
"""


def store_strength(c, P: dict) -> int:
    """Strength on the evening before each gap-up of the year, for the ones that have none stored yet."""
    G = pd.read_parquet(newmix.GAPS)
    want = [(d, s) for d, s in G[G.date < thisyear.LIVE][["date", "symbol"]].itertuples(index=False)]
    want += c.execute("SELECT date, symbol FROM gap_signals WHERE date>=? AND found=date", (thisyear.LIVE,)).fetchall()
    have = set(c.execute("SELECT date, symbol FROM strongjump_strength").fetchall())
    todo = sorted(set(want) - have)
    if not todo:
        return 0
    from canslim import factors
    F = factors.price_factors(P)
    U, ix = factors.universe_mask(P, F), P["close"].index
    ranks = {}
    for d, s in todo:
        i = ix.get_indexer([pd.Timestamp(d)])[0]
        if i < 1:
            raise RuntimeError(f"no prices for {d}")
        if i not in ranks:
            e = ix[i - 1]
            ranks[i] = F["rs_ibd"].loc[e].where(U.loc[e].fillna(False).astype(bool)).rank(pct=True)
        x = ranks[i].get(s)
        c.execute("INSERT OR IGNORE INTO strongjump_strength VALUES(?,?,?)", (d, s, None if x is None or x != x else float(x)))
    c.commit()
    return len(todo)


def store(c, name: str, r: dict, last: str, label=lambda s, d, kind: kind) -> tuple:
    """Write a result of newmix.system to {name}_equity, _trades and _pending (also used by canslim/holdlonger.py)."""
    E = pd.DataFrame(r["eq"]).rename(columns={"fund": "gold"})
    E = pd.concat([pd.DataFrame([{"date": thisyear.BASE, "equity": CAPITAL, "cash": CAPITAL, "gold": 0.0, "n_pos": 0, "n_gap": 0, "added": CAPITAL, "unit": 1.0}]), E], ignore_index=True)
    for col, index in (("nifty500", "NIFTY500"), ("nifty50", "NIFTY50")):
        ix = thisyear.index_close(index)
        E[col] = [float(ix.loc[:pd.Timestamp(d)].iloc[-1]) for d in E.date]
    T = pd.DataFrame(r["trades"]).drop(columns=["nfail", "peak"], errors="ignore")
    T["bought_as"] = [label(t.symbol, t.signal_date, t.bought_as) for t in T.itertuples()]
    Q = pd.DataFrame([(last, s, "BUY", label(s, last, k)) for s, k in r["buy"]] + [(last, s, "SELL", w) for s, w in r["sell"].items()],
                     columns=["signal_date", "symbol", "side", "reason"])
    for table, df in (("equity", E), ("trades", T), ("pending", Q)):
        c.execute(f"DELETE FROM {name}_{table}")
        if len(df):
            df.to_sql(f"{name}_{table}", c, if_exists="append", index=False)
    c.commit()
    return E, T, Q


def run(c=None, P: dict | None = None) -> dict:
    own, c = c is None, c or db.connect()
    c.executescript(gapfill.SCHEMA + SCHEMA)
    db.add_columns(c, "strongjump_equity", "added", "unit")
    if P is None:
        from canslim import data
        P = data.panels()
    new = store_strength(c, P)
    strong = set(c.execute("SELECT date, symbol FROM strongjump_strength WHERE before>=?", (STRONG,)).fetchall())
    r, dates = newmix.system(c, strong)
    last = dates[-1]
    label = lambda s, d, kind: "strong jump" if kind == "gap-up" and (d, s) in strong else kind
    E, T, Q = store(c, "strongjump", r, last, label)
    if own:
        c.close()
    e = E.iloc[-1]
    return {"as_of": last, "equity": round(e.equity), "since 1 Jan": f"{e.unit - 1:+.1%}", "money put in": round(e.added), "stocks": int(e.n_pos),
            "strong jumps bought": int((T.bought_as == "strong jump").sum()), "new gap-ups ranked": new, "to do": len(Q)}


if __name__ == "__main__":
    print(run())
