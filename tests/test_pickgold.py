"""Offline checks of the "Our picks + gold" portfolio.   run: python -m unittest tests.test_pickgold"""
import unittest

import pandas as pd

from canslim import cashfund as cf
from canslim.pickgold import gold_bars
from tests.test_cashfund import DAYS, IND, UP, px


def gold(opens, closes):
    return pd.DataFrame({"open": opens, "high": closes, "low": opens, "close": closes, "volume": 1.0}, index=pd.to_datetime(DAYS))


class PicksAndGold(unittest.TestCase):
    def test_idle_cash_earns_the_gold_return(self):
        c = [100.0 + i for i in range(8)]
        r = cf.simulate({d: [] for d in DAYS}, UP, IND, **px(["A"]), fund=cf.Fund(gold_bars(gold(c, c))))
        self.assertAlmostEqual(r["eq"][-1]["equity"], cf.CAPITAL * 0.999 * 107 / 101, places=4)

    def test_same_stocks_as_the_main_rules(self):
        passing = {d: ["A"] if i < 3 else ["B"] for i, d in enumerate(DAYS)}
        key = lambda r: [(t["symbol"], t["entry_date"], t["exit_date"]) for t in r["trades"]]
        g = cf.Fund(gold_bars(gold([50.0] * 8, [50.0] * 8)))
        self.assertEqual(key(cf.simulate(passing, UP, IND, **px(["A", "B"]))), key(cf.simulate(passing, UP, IND, **px(["A", "B"]), fund=g)))

    def test_zero_open_uses_the_last_close(self):
        b = gold_bars(gold([50.0, 0.0] + [50.0] * 6, [51.0] * 8))
        self.assertEqual(b["fill"].iloc[1], 51.0)


if __name__ == "__main__":
    unittest.main()
