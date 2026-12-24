"""Offline checks of the three-way paper portfolio.   run: python -m unittest tests.test_threeway"""
import unittest

import numpy as np
import pandas as pd

from canslim.threeway import in_india, simulate

D = pd.bdate_range("2026-01-01", periods=10)


def fund(o, c=None):
    return pd.DataFrame({"open": o, "close": o if c is None else c}, index=D, dtype=float)


class Threeway(unittest.TestCase):
    def test_bought_at_the_next_open_not_before(self):
        r = simulate(pd.Series(1.0, D), fund([100] * 10), [D[2]], cost=0)
        self.assertEqual(list(r["eq"].us[:3]), [0, 0, 0])
        self.assertAlmostEqual(r["eq"].us.iloc[3], 1 / 3)
        self.assertEqual(r["moves"][0][0], D[3])

    def test_fund_gains_count_from_the_open(self):
        r = simulate(pd.Series(1.0, D), fund([100] * 10, [100, 100, 100, 110] + [110] * 6), [D[2]], cost=0)
        self.assertAlmostEqual(r["eq"].sum(axis=1).iloc[3], 1 + 0.1 / 3)

    def test_reset_and_cost(self):
        o = [100, 100, 100, 200, 200, 200, 200, 200, 200, 200]
        r = simulate(pd.Series(1.0, D), fund(o), [D[0], D[5]], cost=0.004)
        e = r["eq"].iloc[-1]
        self.assertAlmostEqual(e.us / e.sum(), 1 / 3, places=3)
        self.assertLess(r["moves"][1][3], 0)
        first = 1 / 3 * 0.004
        worth = 2 / 3 + (1 / 3 - first) * 2
        self.assertAlmostEqual(e.sum(), worth - (worth * -1 / 3 + (1 / 3 - first) * 2) * 0.004)

    def test_no_fund_price_waits(self):
        r = simulate(pd.Series(1.0, D), fund([100, np.nan, np.nan] + [100] * 7), [D[0]], cost=0)
        self.assertEqual(r["moves"][0][0], D[3])

    def test_us_close_of_the_same_date_is_not_used(self):
        us = pd.DataFrame({"usd": [10.0, 20.0, 30.0], "inr": 90.0}, index=D[[0, 1, 3]])
        self.assertTrue(np.isnan(in_india(us, D[:1]).close.iloc[0]))
        self.assertEqual(list(in_india(us, D[1:5]).close), [900.0, 1800.0, 1800.0, 2700.0])

    def test_no_look_ahead(self):
        rng = np.random.default_rng(0)
        mg, f = pd.Series(np.exp(rng.normal(0, .01, 10).cumsum()), D), fund(100 * np.exp(rng.normal(0, .01, 10).cumsum()))
        full = simulate(mg, f, [D[0], D[4]])["eq"]
        pd.testing.assert_frame_equal(full.iloc[:7], simulate(mg.iloc[:7], f.iloc[:7], [D[0], D[4]])["eq"])


if __name__ == "__main__":
    unittest.main()
