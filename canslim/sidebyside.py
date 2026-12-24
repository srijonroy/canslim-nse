"""All systems side by side: each as if started with Rs 10 lakh on 1 January 2026, one value per scan date (user, 2026-12-24: "we need multiple
systems, thats why side by side, each updating daily, and what i am observing is money rotates"). First view on the Paper portfolio page.

Nothing new is decided here: values come from thisyear, newmix, strongjump and holdlonger, or from the same simulate() as each system's own page, started on 1 January.
value = what the first Rs 10 lakh became: new money put in for picked stocks (thisyear, newmix, strongjump, holdlonger) is never counted as profit.
Gold, Bitcoin and the Nifty 500 are there to show where the money went. No portfolio follows the leader: that lost to staying put (PLAN15.md).
Momentum rankings before momgold.START are in PICKS, worked out on 24 Dec 2026 with momgold.ranking. Runs last; rebuilt on every run.

usage: python -m canslim.sidebyside
"""
import pandas as pd

from canslim import db, holdlonger, momgold, newmix, strongjump, thisyear
from canslim.data import adjust
from canslim.paper import CAPITAL
from canslim.pickgold import gold_bars

PICKS = thisyear.LISTS.parent / "momgold_2026.parquet"
OURS, GAPS, LATER, JUMPS, MIX, MOM = SYSTEMS = ["Our system (CAN SLIM)", "Our picks + gap-ups + gold", "Sells after 2 failed rules", "Strong results jumps first",
                                                "New mix", "Momentum + half gold"]            # this order keeps neighbouring chart colours apart
REFS = ["Nifty 500", "Gold", "Bitcoin"]
SCHEMA = "CREATE TABLE IF NOT EXISTS sidebyside(date TEXT, name TEXT, value REAL, PRIMARY KEY(date, name));"


def momentum(c, P: dict) -> pd.Series:
    """Momentum + half gold from 1 January, by momgold.simulate."""
    T = pd.read_parquet(PICKS)[["date", "symbol"]]
    rows = [r for r in T.itertuples(index=False) if r[0] <= momgold.START]
    rows += c.execute("SELECT date, symbol FROM momgold_picks WHERE date>? ORDER BY date, rank", (momgold.START,)).fetchall()
    picks = {}
    for d, s in rows:
        picks.setdefault(pd.Timestamp(d), []).append(s)
    days = P["close"].loc[thisyear.START:].index
    E = momgold.simulate(picks, P["open"].loc[days], P["close"].loc[days], adjust(pd.read_parquet(momgold.GOLD_FILE)))["eq"]
    return pd.Series(E.equity.values, [f"{d:%Y-%m-%d}" for d in E.date])


def run(c=None, P: dict | None = None) -> dict:
    own, c = c is None, c or db.connect()
    c.executescript(strongjump.SCHEMA + holdlonger.SCHEMA + SCHEMA)
    if P is None:
        from canslim import data
        P = data.panels()
    a = pd.read_sql("SELECT date, unit, nifty500 FROM thisyear_equity ORDER BY date", c, index_col="date")
    m = pd.read_sql("SELECT date, equity, sys_equity FROM newmix_equity ORDER BY date", c, index_col="date")
    j = pd.read_sql("SELECT date, unit FROM strongjump_equity ORDER BY date", c, index_col="date").unit * CAPITAL
    h = pd.read_sql("SELECT date, unit FROM holdlonger_equity ORDER BY date", c, index_col="date").unit * CAPITAL
    bars = gold_bars(pd.read_parquet(momgold.GOLD_FILE))
    B = pd.read_parquet(newmix.BTC_FILE)
    asof = lambda s, d: float(s.iloc[s.index.searchsorted(d, side="right") - 1])
    V = {OURS: a.unit * CAPITAL, GAPS: m.sys_equity, MIX: m.equity, MOM: momentum(c, P), JUMPS: j, LATER: h, "Nifty 500": a.nifty500,
         "Gold": pd.Series({d: asof(bars.close, pd.Timestamp(d)) for d in a.index}),
         "Bitcoin": pd.Series({d: asof(B.usd * B.inr, pd.Timestamp(d) - pd.Timedelta(days=1)) for d in a.index})}
    out, last = [], a.index[-1]
    for n in SYSTEMS + REFS:
        if V[n].empty:                                                       # its own step failed: listed as not up to date below
            continue
        v = V[n][V[n].index.isin(a.index)].dropna()
        v = v / v.iloc[0] * CAPITAL if n in REFS else v
        if thisyear.BASE not in v.index:
            v = pd.concat([pd.Series({thisyear.BASE: CAPITAL}), v])
        out += [(d, n, float(x)) for d, x in v.items()]
    c.execute("DELETE FROM sidebyside")
    c.executemany("INSERT INTO sidebyside VALUES(?,?,?)", out)
    c.commit()
    now = {n: v for n, v in c.execute("SELECT name, value FROM sidebyside WHERE date=?", (last,))}
    if own:
        c.close()
    behind = [n for n in SYSTEMS + REFS if n not in now]
    return {"as_of": last, **{n: f"{now[n] / CAPITAL - 1:+.1%}" for n in SYSTEMS + REFS if n in now}, **({"NOT UP TO DATE": behind} if behind else {})}


if __name__ == "__main__":
    print(run())
