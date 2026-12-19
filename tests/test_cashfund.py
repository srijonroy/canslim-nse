"""Offline checks of the idle-cash-in-a-fund portfolio.

run: python -m unittest tests.test_cashfund
"""
import unittest

import pandas as pd

from canslim import cashfund as cf
from tests.test_picktrack import market

DAYS = [f"2026-01-{d:02d}" for d in range(5, 13)]
UP = {d: "CONFIRMED_UPTREND" for d in DAYS}
IND = lambda s, d: None


def fund(prices, cost=0.001):
    return cf.Fund(pd.DataFrame({"fill": prices, "close": prices}, index=pd.to_datetime(DAYS)), cost)


def px(syms, price=100.0):
    return market({s: {d: (price, price) for d in DAYS} for s in syms})


class CashFund(unittest.TestCase):
    def test_cash_is_parked_and_money_adds_up(self):
        r = cf.simulate({d: ["A"] for d in DAYS}, UP, IND, **px(["A"]), fund=fund([50.0 + i for i in range(8)]))
        e = r["eq"][1]
        self.assertAlmostEqual(e["cash"], 0)
        self.assertAlmostEqual(e["fund"], cf.CAPITAL * 0.9 * 0.999, places=4)
        self.assertEqual([m["side"] for m in r["moves"]], ["BUY"])
        self.assertAlmostEqual(r["eq"][-1]["fund"], e["fund"] * 57 / 51, places=4)

    def test_fund_pays_for_a_new_stock(self):
        passing = {d: ["A"] if i < 3 else ["A", "B"] for i, d in enumerate(DAYS)}
        r = cf.simulate(passing, UP, IND, **px(["A", "B"]), fund=fund([50.0] * 8))
        b = next(t for t in r["trades"] if t["symbol"] == "B")
        self.assertEqual(b["entry_date"], DAYS[4])
        sale = r["moves"][1]
        self.assertEqual((sale["side"], sale["date"]), ("SELL", DAYS[4]))
        self.assertAlmostEqual(sale["amount"], b["invested"], places=4)
        self.assertGreaterEqual(min(e["cash"] for e in r["eq"]), -1e-6)

    def test_units_bought_yesterday_cannot_pay(self):
        passing = {d: [] if i == 0 else ["A"] for i, d in enumerate(DAYS)}        # fund bought on day 1, buy signal day 1
        r = cf.simulate(passing, UP, IND, **px(["A"]), fund=fund([50.0] * 8))
        self.assertEqual([t["entry_date"] for t in r["trades"]], [DAYS[3]])       # not day 2: units not settled

    def test_carrying_on_from_a_state_changes_nothing(self):
        passing = {d: ["A", "B"] if i % 5 else ["B"] for i, d in enumerate(DAYS)}
        whole = cf.simulate(passing, UP, IND, **px(["A", "B"]))
        a = cf.simulate({d: passing[d] for d in DAYS[:4]}, UP, IND, **px(["A", "B"]))
        b = cf.simulate({d: passing[d] for d in DAYS[4:]}, UP, IND, **px(["A", "B"]), start=a["state"])
        self.assertEqual([e["equity"] for e in a["eq"] + b["eq"]], [e["equity"] for e in whole["eq"]])

    def test_fund_price_ignores_a_bad_first_print(self):
        i = pd.to_datetime(DAYS[:2])
        etf = pd.DataFrame({"open": [100.0, 88.0], "high": [100.0, 103.0], "low": [100.0, 88.0], "close": [100.0, 102.0],
                            "volume": [1.0, 1.0]}, index=i)
        idx = pd.DataFrame({"open": [1000.0, 1010.0], "close": [1000.0, 1020.0]}, index=i)
        self.assertAlmostEqual(cf.fund_bars(etf, idx)["fill"].iloc[1], 101.0)


if __name__ == "__main__":
    unittest.main()
