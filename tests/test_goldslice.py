"""Offline checks of the 80% system + 20% gold paper portfolio.   run: python -m unittest tests.test_goldslice"""
import unittest

import numpy as np
import pandas as pd

from canslim.cashfund import Fund
from canslim.goldslice import simulate

D = ["2026-12-28", "2026-12-29", "2026-12-30", "2026-12-31", "2027-01-01", "2027-01-04", "2027-01-05"]


def gold(fill, close=None, days=D, cost=0.0):
    return Fund(pd.DataFrame({"fill": fill, "close": fill if close is None else close}, index=pd.DatetimeIndex(days), dtype=float), cost)


def sys_(*v):
    return pd.Series(v, index=D[:len(v)], dtype=float)


class GoldSlice(unittest.TestCase):
    def test_gold_is_bought_at_the_next_open(self):
        r = simulate(sys_(*[5] * 3), gold([100, 100, 100], [100, 110, 110], D[:3]), 1000, cost=0)
        self.assertEqual((r["eq"][0]["gold"], r["eq"][0]["cash"], r["eq"][0]["system"]), (0, 200, 800))
        self.assertAlmostEqual(r["eq"][1]["gold"], 220)              # gains count from that open
        self.assertEqual((r["moves"][0]["date"], r["moves"][0]["from_system"], r["due"]), (D[1], 0, None))

    def test_costs(self):
        f = gold([100] * 7, cost=.001)
        self.assertAlmostEqual(simulate(sys_(*[5] * 3), f, 1000)["eq"][-1]["equity"], 1000 - .2)      # only the gold is bought
        r = simulate(sys_(5, 5, 5, 5, 10, 10, 10), f, 1000)                                            # system doubles: 1600 + 199.8
        move = 1799.8 * .2 - 199.8
        self.assertAlmostEqual(r["moves"][1]["amount"], move)
        self.assertAlmostEqual(r["eq"][-1]["equity"], 1799.8 - move * .001 - move * (1 / .997 - 1))

    def test_reset_is_decided_on_the_first_scan_of_the_year_and_done_at_the_next_open(self):
        v = sys_(5, 5, 5, 5, 10, 10, 10)
        r = simulate(v.iloc[:5], gold([100] * 7), 1000, cost=0)
        self.assertAlmostEqual(r["due"], 1800 * .2 - 200)
        self.assertEqual(len(r["moves"]), 1)
        r = simulate(v, gold([100] * 7), 1000, cost=0)
        self.assertEqual([m["date"] for m in r["moves"]], [D[1], D[5]])
        self.assertAlmostEqual(r["eq"][5]["gold"] / r["eq"][5]["equity"], .2)
        self.assertIsNone(r["due"])

    def test_gold_is_sold_after_it_rose(self):
        r = simulate(sys_(*[5] * 7), gold([100, 100, 100, 200, 200, 200, 200]), 1000, cost=.003)
        self.assertAlmostEqual(r["moves"][1]["amount"], 1200 * .2 - 400)
        self.assertAlmostEqual(r["eq"][-1]["equity"], 1200 - 160 * .003)

    def test_no_gold_price_waits(self):
        f = gold([100, 100, 100], days=[D[0], D[3], D[4]])
        r = simulate(sys_(*[5] * 5), f, 1000, cost=0)
        self.assertEqual((r["eq"][2]["cash"], r["moves"][0]["date"]), (200, D[3]))

    def test_no_look_ahead(self):
        x = np.exp(np.random.default_rng(0).normal(0, .02, (2, 7)).cumsum(1)) * 100
        f = lambda n: gold(x[1][:n], days=D[:n], cost=.001)
        full = simulate(sys_(*x[0]), f(7))["eq"]
        for n in range(2, 8):
            self.assertEqual(full[:n], simulate(sys_(*x[0][:n]), f(n))["eq"])


if __name__ == "__main__":
    unittest.main()
