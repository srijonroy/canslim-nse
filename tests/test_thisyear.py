"""Offline checks of the "This year" portfolio.   run: python -m unittest tests.test_thisyear"""
import sqlite3
import unittest

import pandas as pd

from canslim import paper, thisyear


class ThisYear(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        src = sqlite3.connect(f"file:{paper.PRICES.parent / 'canslim.db'}?mode=ro", uri=True)
        cls.c = sqlite3.connect(":memory:")
        src.backup(cls.c)
        cls.out = thisyear.run(cls.c)
        cls.T = pd.read_sql("SELECT * FROM thisyear_trades", cls.c)
        cls.E = pd.read_sql("SELECT * FROM thisyear_equity ORDER BY date", cls.c)
        cls.dates, cls.market, cls.snaps = thisyear.inputs(cls.c)

    def test_profits_add_up(self):
        self.assertAlmostEqual(self.E.added.iloc[-1] + self.T.pnl.sum(), self.E.equity.iloc[-1], delta=1)          # added: money put in so far

    def test_starts_in_cash_from_the_last_close_of_2025(self):
        self.assertEqual((self.E.date[0], self.E.equity[0], self.E.date[1], self.E.n_pos[1]), ("2025-12-31", paper.CAPITAL, "2026-01-01", 0))

    def test_every_buy_was_on_the_list_the_evening_before_at_the_next_open(self):
        for r in self.T.itertuples():
            s = self.snaps[r.signal_date]
            self.assertEqual(s.at[r.symbol, "n_fail"], 0, r.symbol)
            self.assertIn(self.market[r.signal_date], paper.BUY_STATES)
            self.assertEqual((r.entry_date, r.entry), (lambda f: (f"{f[0]:%Y-%m-%d}", f[1]))(paper.next_open(r.symbol, r.signal_date)))
            self.assertGreater(r.entry_date, r.signal_date)

    def test_never_more_than_ten_stocks_and_no_missing_day(self):
        self.assertLessEqual(self.E.n_pos.max(), paper.N)
        ix = thisyear.index_close("NIFTY500").loc[thisyear.START:self.dates[-1]]
        self.assertEqual([f"{d:%Y-%m-%d}" for d in ix.index], self.dates)


if __name__ == "__main__":
    unittest.main()
