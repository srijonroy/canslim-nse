"""Strong results jumps first (gapfill.simulate with `strong`, canslim/strongjump.py). Run: python tests/test_strongjump.py"""
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from canslim import gapfill as gf  # noqa: E402
from canslim import strongjump as J  # noqa: E402
from tests.test_gapfill import CS, DAYS, DOWN, IND, UP, flat  # noqa: E402

FULL = {d: CS for d in DAYS}


def go(passing, gaps, px, state=UP, strong=None, ind=IND):
    r = gf.simulate(passing, state, ind, gaps, **px, strong=strong)
    assert abs(r["eq"][-1]["equity"] - gf.CAPITAL - sum(t["pnl"] for t in r["trades"])) < 1e-4
    assert max(e["n_pos"] for e in r["eq"]) <= gf.N
    return r, {t["symbol"]: t for t in r["trades"]}


def test_takes_the_slot_of_the_smallest_gain():
    px = flat(CS + ["G"], S4=[100, 100, 100, 99, 99, 99, 99, 99])
    r, t = go(FULL, {DAYS[3]: ["G"]}, px, strong={(DAYS[3], "G")})
    assert (t["G"]["entry_date"], t["G"]["bought_as"]) == (DAYS[4], "gap-up")
    s4 = [x for x in r["trades"] if x["symbol"] == "S4"]
    assert (s4[0]["exit_date"], s4[0]["why"]) == (DAYS[4], "made room for a strong results jump")
    assert (t["G"]["exit_date"], t["G"]["why"]) == (DAYS[5], "gave its slot to a CAN SLIM stock")       # S4 is still on the list, so it comes back
    assert s4[1]["entry_date"] == DAYS[5]


def test_without_the_mark_nothing_changes():
    px = flat(CS + ["G"], S4=[100, 100, 100, 99, 99, 99, 99, 99])
    a, b = go(FULL, {DAYS[3]: ["G"]}, px, strong=None), go(FULL, {DAYS[3]: ["G"]}, px, strong={(DAYS[2], "G")})
    assert a == b and "G" not in a[1]


def test_bought_in_a_falling_market_and_before_the_list():
    r, t = go({d: [] for d in DAYS}, {DAYS[1]: ["G"]}, flat(["G"]), DOWN, {(DAYS[1], "G")})
    assert t["G"]["entry_date"] == DAYS[2]
    passing = {d: CS[:9] if i < 2 else CS for i, d in enumerate(DAYS)}                    # one free slot: S9 and G want it on the same evening
    r, t = go(passing, {DAYS[2]: ["G"]}, flat(CS + ["G"]), UP, {(DAYS[2], "G")})
    assert t["G"]["entry_date"] == DAYS[3] and t["S9"]["entry_date"] > DAYS[3]


def test_three_per_industry_still_holds():
    ind = lambda s, d: "X" if s in ("S0", "S1", "S2", "G") else s
    r, t = go(FULL, {DAYS[3]: ["G"]}, flat(CS + ["G"]), UP, {(DAYS[3], "G")}, ind)
    assert "G" not in t


def test_no_look_ahead():
    """Prices after a day must not change that day or any before it."""
    rng = np.random.default_rng(1)
    walk = {s: 100 * np.exp(np.cumsum(rng.normal(0, .02, len(DAYS)))) for s in CS + ["G"]}
    k = 5
    late = {s: np.r_[v[:k], v[k:] * rng.uniform(.5, 2)] for s, v in walk.items()}
    a, b = (go(FULL, {DAYS[3]: ["G"]}, flat([], **p), strong={(DAYS[3], "G")})[0]["eq"] for p in (walk, late))
    assert a[:k] == b[:k] and a[k:] != b[k:]


def test_a_stored_strength_is_never_rewritten():
    c = sqlite3.connect(":memory:")
    c.executescript(gf.SCHEMA + J.SCHEMA)
    G = pd.read_parquet(J.newmix.GAPS)
    c.executemany("INSERT INTO strongjump_strength VALUES(?,?,?)", {(d, s, .123) for d, s in G[["date", "symbol"]].itertuples(index=False)})
    assert J.store_strength(c, None) == 0                                                 # nothing missing: prices are not even needed
    assert {x for x, in c.execute("SELECT before FROM strongjump_strength")} == {.123}


if __name__ == "__main__":
    for n, f in sorted(globals().copy().items()):
        if n.startswith("test_"):
            f()
            print("ok", n)
