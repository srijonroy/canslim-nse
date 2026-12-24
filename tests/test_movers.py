"""Offline checks of the "On the move" scanner.   run: python -m unittest tests.test_movers"""
import unittest

import numpy as np
import pandas as pd

from canslim.movers import MIN_AGE, lists, runs

D = pd.bdate_range("2025-01-01", periods=200)
FLAT = pd.Series(100.0, index=D)


def stock(up=0.01, start=100, stop=None):
    p = np.full(200, 100.0)
    for i in range(start, 200):
        p[i] = p[i - 1] * (1 + (up if stop is None or i < stop else -0.06))
    return p


class OnTheMove(unittest.TestCase):
    def setUp(self):
        self.c = pd.DataFrame({"UP": stock(), "FLAT": 100.0, "BROKE": stock(stop=140)}, index=D)
        self.r = runs(self.c, FLAT)

    def test_run_starts_with_the_rise_and_lists_after_three_weeks(self):
        self.assertEqual(self.r["start"].UP.iloc[150], 100)
        on = np.flatnonzero(self.r["on"].UP.values)
        self.assertEqual(on[0], 100 + MIN_AGE - 1)
        self.assertFalse(self.r["on"].FLAT.any())

    def test_run_ends_after_a_break(self):
        self.assertTrue(self.r["on"].BROKE.iloc[139])
        self.assertEqual(self.r["age"].BROKE.iloc[160], 0)

    def test_moving_with_the_market_is_not_enough(self):
        self.assertFalse(runs(self.c[["UP"]], self.c["UP"])["on"].any().any())

    def test_no_peeking(self):
        for t in (115, 130, 145, 170):
            cut = runs(self.c.iloc[:t + 1], FLAT.iloc[:t + 1])
            for k in ("age", "rel", "on"):
                pd.testing.assert_series_equal(cut[k].iloc[-1], self.r[k].iloc[t])

    def test_list_order_and_new_flag(self):
        c = self.c.assign(FAST=stock(0.02, 110))
        P, U = {"close": c, "volume": c * 0 + 1000.0}, c.notna()
        x = lists(P, U, FLAT, [D[126], D[139]], {"UP": "Steel"})
        self.assertEqual(x[x.date == f"{D[139]:%Y-%m-%d}"].symbol.iloc[0], "FAST")
        new = x[x.symbol == "FAST"].set_index("date").is_new
        self.assertEqual(list(new), [1, 0])
        self.assertEqual(x[x.symbol == "UP"].industry.iloc[0], "Steel")


if __name__ == "__main__":
    unittest.main()
