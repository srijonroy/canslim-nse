"""Sells after 2 failed rules (gapfill.simulate with `may_hold`, canslim/holdlonger.py). Run: python tests/test_holdlonger.py"""
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from canslim import db, gapfill as gf, holdlonger as H, newmix, thisyear  # noqa: E402
from tests.test_gapfill import CS, DAYS, IND, UP, flat  # noqa: E402

LEFT = {d: CS if i < 2 else [s for s in CS if s != "S4"] for i, d in enumerate(DAYS)}               # S4 stops passing every rule on day 2


def go(may_hold, passing=LEFT, px=None):
    r = gf.simulate(passing, UP, IND, {}, **(px or flat(CS)), may_hold=may_hold)
    assert abs(r["eq"][-1]["equity"] - gf.CAPITAL - sum(t["pnl"] for t in r["trades"])) < 1e-4
    return r, {t["symbol"]: t for t in r["trades"]}


def test_one_failed_rule_is_kept():
    assert go(None)[1]["S4"]["why"] == "fails a rule (3 scans in a row)"
    t = go({d: set(CS) for d in DAYS})[1]["S4"]
    assert t["status"] == "open" and t["why"] == ""


def test_two_failed_rules_three_scans_running():
    t = go({d: set(CS) if i < 3 else set(CS) - {"S4"} for i, d in enumerate(DAYS)})[1]["S4"]        # two rules failed from day 3 on
    assert (t["exit_signal_date"], t["exit_date"], t["why"]) == (DAYS[5], DAYS[6], "fails 2 or more rules (3 scans in a row)")
    t = go({d: set(CS) if i != 3 else set(CS) - {"S4"} for i, d in enumerate(DAYS)})[1]["S4"]       # one bad scan starts the count again
    assert t["status"] == "open"


def test_the_stop_still_works():
    t = go({d: set(CS) for d in DAYS}, px=flat(CS, S4=[100, 100, 100, 91, 91, 91, 91, 91]))[1]["S4"]
    assert t["why"] == "8% stop" and t["exit_date"] == DAYS[4]


def test_a_stock_with_one_failed_rule_is_never_bought():
    assert "Z" not in go({d: set(CS) | {"Z"} for d in DAYS}, px=flat(CS + ["Z"]))[1]


def test_no_look_ahead():
    rng = np.random.default_rng(1)
    k, all_ = 5, {d: set(CS) for d in DAYS}
    cut = {d: set(CS) if i < k else set() for i, d in enumerate(DAYS)}
    walk = {s: 100 * np.exp(np.cumsum(rng.normal(0, .02, len(DAYS)))) for s in CS}
    assert go(all_, px=flat([], **walk))[0]["eq"][:k] == go(cut, px=flat([], **walk))[0]["eq"][:k]


def test_on_the_real_database():
    c = sqlite3.connect(f"file:{Path(db.DB).as_posix()}?mode=ro", uri=True)
    M, (dates, _, snaps) = H.may_hold(c), thisyear.inputs(c)
    assert list(M) == dates                                                                        # a day for every scan of the year
    early = [d for d in dates if d < thisyear.LIVE]
    X = pd.read_parquet(H.MISSES)
    assert set(X.date) == set(early) and not X.duplicated().any()
    assert not {(d, s) for d, s in X.itertuples(index=False) if s in set(snaps[d].index)}           # fails one = not on that day's list
    assert all(set(snaps[d].index[snaps[d].n_fail == 0]) <= M[d] for d in dates)
    T = pd.read_sql("SELECT * FROM holdlonger_trades", c)
    a = {(t.symbol, t.signal_date) for t in T[T.bought_as == "CAN SLIM"].itertuples()}
    assert all(s in set(snaps[d].index[snaps[d].n_fail == 0]) for s, d in a)                       # every buy passed all 8 rules that evening
    for t in T[T.why.str.startswith("fails 2")].itertuples():
        i = dates.index(t.exit_signal_date)
        assert all(t.symbol not in M[d] for d in dates[i - 2:i + 1]), t
    r = pd.DataFrame(newmix.system(c)[0]["eq"])                                                    # without the option: the figures of the other systems
    assert abs(r.unit.iloc[-1] * 1e6 - c.execute("SELECT sys_equity FROM newmix_equity ORDER BY date DESC LIMIT 1").fetchone()[0]) < 1e-3


if __name__ == "__main__":
    for n, f in sorted(globals().copy().items()):
        if n.startswith("test_"):
            f()
            print("ok", n)
