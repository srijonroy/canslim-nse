"""Paper portfolio "Sells after 2 failed rules": Our picks + gap-ups + gold, but a stock is sold for the rules only after it has failed two or
more of the 8 on 3 scans running (today's other systems: one or more). Buys, the 8% stop, gap-ups and gold are unchanged. Started with Rs 10 lakh
on 1 January 2026. Seventh system on the side-by-side page (user, 2026-12-24: "failed 2 rules are also good. with the gold and gap ups").

gapfill.simulate with `may_hold`. Test: studies/grid/one_miss.py, sell_later.py, data/tune/better-system/PLAN20.md. The rule was chosen when its good
2026 was known; from 2016 to 2025 it made less than selling after one failed rule. Only days after BUILT are a real record.
Stocks that failed exactly one rule before thisyear.LIVE are in MISSES (made once by `sell_later WORKDIR save`), later ones in the stored scans.
Rebuilt on every run. Nothing is ever ordered.

usage: python -m canslim.holdlonger
"""
import pandas as pd

from canslim import db, gapfill, newmix, strongjump, thisyear

BUILT = "2026-12-23"
MISSES = thisyear.LISTS.parent / "misses_2026.parquet"
SCHEMA = "".join(s + ";" for s in strongjump.SCHEMA.split(";") if "CREATE" in s and "_strength" not in s).replace("strongjump_", "holdlonger_")


def may_hold(c) -> dict:
    """{scan date: stocks that pass every rule or fail exactly one}. A stock without a row that day (left the universe) is not in it."""
    M = pd.read_parquet(MISSES)
    out = {}
    for d, s in M[M.date < thisyear.LIVE][["date", "symbol"]].itertuples(index=False):
        out.setdefault(d, set()).add(s)
    dates, _, snaps = thisyear.inputs(c)
    return {d: out.get(d, set()) | set(snaps[d].index[snaps[d].n_fail == 0]) if d < thisyear.LIVE else set(snaps[d].index[snaps[d].n_fail <= 1]) for d in dates}


def run(c=None) -> dict:
    own, c = c is None, c or db.connect()
    c.executescript(gapfill.SCHEMA + SCHEMA)
    r, dates = newmix.system(c, may_hold=may_hold(c))
    E, T, Q = strongjump.store(c, "holdlonger", r, dates[-1])
    if own:
        c.close()
    e = E.iloc[-1]
    return {"as_of": dates[-1], "equity": round(e.equity), "since 1 Jan": f"{e.unit - 1:+.1%}", "money put in": round(e.added), "stocks": int(e.n_pos), "to do": len(Q)}


if __name__ == "__main__":
    print(run())
