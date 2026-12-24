"""The new mix (canslim/newmix.py). Run: python tests/test_newmix.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from canslim import newmix as N  # noqa: E402

DAYS = pd.bdate_range("2026-01-01", "2026-03-31")
KEYS = [f"{d:%Y-%m-%d}" for d in DAYS]
ALL = pd.date_range("2025-06-01", "2026-04-01")


def flat(v=100.0, ix=ALL):
    return pd.Series(v, index=ix, dtype=float)


def test_parts_add_up():
    rng = np.random.default_rng(1)
    walk = lambda ix, s: pd.Series(100 * np.exp(np.cumsum(rng.normal(0, s, len(ix)))), ix)
    r = N.simulate(pd.Series(walk(DAYS, .015).values, KEYS), walk(ALL, .03), walk(ALL, .01))
    for e in r["eq"]:
        assert abs(e["system"] + e["btc"] + e["waiting"] + e["margin"] - e["equity"]) < 1e-6
        assert e["btc"] == 0 or e["waiting"] == 0


def test_flat_prices_only_pay_carry_and_earn_interest():
    e = N.simulate(pd.Series(1.0, KEYS), flat(), flat())["eq"]
    years = (DAYS[-1] - DAYS[0]).days / 365
    want = 1e6 * (1 + (.3 * .05 - .5 * .07) * years)                      # 30% in the liquid fund, futures cost 7% on 50%
    assert abs(e[-1]["equity"] - want) < 700 and all(x["btc"] == 0 for x in e)


def test_bitcoin_is_bought_after_the_signal_not_at_it():
    b = flat()
    b["2026-01-12":] = 120.0                                              # closes above the average on 12 Jan (05:30 on the 13th)
    b["2026-01-13":] = 150.0                                              # the next close, where it is bought
    r = N.simulate(pd.Series(1.0, KEYS), b, flat())
    m = [x for x in r["moves"] if x[1] == "bought Bitcoin"]
    assert m[0][0] == "2026-01-14" and m[0][3] == 150.0                   # seen after the scan of the 13th, bought at 05:30 on the 14th
    e = {x["date"]: x for x in r["eq"]}
    assert e["2026-01-13"]["btc"] == 0 and abs(e["2026-01-14"]["btc"] - m[0][2] * .995) < 1


def test_no_look_ahead():
    """Changing prices after a day must not change that day or any before it."""
    rng = np.random.default_rng(2)
    b, g, s = (pd.Series(100 * np.exp(np.cumsum(rng.normal(0, .03, len(ix)))), k) for ix, k in ((ALL, ALL), (ALL, ALL), (DAYS, KEYS)))
    a = N.simulate(s, b, g)["eq"]
    cut = "2026-02-16"
    b2, g2 = b.copy(), g.copy()
    b2[cut:] *= 3                                                         # that day's Bitcoin close comes after the scan
    g2[pd.Timestamp(cut) + pd.Timedelta(days=1):] *= 3
    z = N.simulate(s, b2, g2)["eq"]
    n = KEYS.index(cut) + 1
    assert a[:n] == z[:n] and a[n:] != z[n:]


def test_a_new_day_only_adds_a_row():
    rng = np.random.default_rng(3)
    b, g, s = (pd.Series(100 * np.exp(np.cumsum(rng.normal(0, .02, len(ix)))), k) for ix, k in ((ALL, ALL), (ALL, ALL), (DAYS, KEYS)))
    full, short = N.simulate(s, b, g)["eq"], N.simulate(s.iloc[:-1], b, g)["eq"]
    assert full[:-1] == short and len(full) == len(short) + 1


def test_margin_is_refilled_when_gold_falls():
    g = flat()
    g["2026-01-20":] = 88.0                                               # -12%: the loss is 6% of the portfolio, more than half the margin
    r = N.simulate(pd.Series(1.0, KEYS), flat(), g)
    assert ("2026-01-20", "margin refilled: gold futures") in [x[:2] for x in r["moves"]]
    e = next(x for x in r["eq"] if x["date"] == "2026-01-20")
    assert abs(e["margin"] / e["equity"] - .10) < 1e-9 and abs(e["gold_fut"] / e["equity"] - .50) < 1e-9


def test_missed_days_are_filled_and_holes_stop_it():
    days = pd.date_range("2026-01-01", "2026-01-20")
    y = pd.DataFrame({"usd": np.arange(20) + 100.0, "inr": 90.0}, days)
    old, today = y.iloc[:10], pd.Timestamp("2026-01-21")
    none = pd.Series(dtype=float)
    assert N.merge(old, y, none, today).equals(y)                         # ten missed days come back in one go
    assert len(N.merge(old, y, none, pd.Timestamp("2026-01-20"))) == 19   # today's unfinished day is not stored
    hole = y.drop(days[14])
    assert N.merge(old, hole, y.usd, today).usd[days[14]] == y.usd[days[14]]          # the second source fills it
    try:
        N.merge(old, hole, none, today)
        raise AssertionError("a hole went through")
    except RuntimeError as e:
        assert "2026-01-15" in str(e)


def test_wrong_prices_are_not_stored():
    days = pd.date_range("2026-01-01", "2026-01-20")
    y = pd.DataFrame({"usd": 100.0, "inr": 90.0}, days)
    b = y.usd.copy()
    y.loc[days[15], ["usd", "inr"]] = 130.0, 95.0                         # both wrong on Yahoo
    x = N.merge(y.iloc[:10], y, b, pd.Timestamp("2026-01-21"))
    assert x.usd[days[15]] == 100.0 and x.inr[days[15]] == 90.0


if __name__ == "__main__":
    T = [f for n, f in sorted(globals().items()) if n.startswith("test_")]
    for f in T:
        f()
        print("ok", f.__name__)
    print(len(T), "passed")
