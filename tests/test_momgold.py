"""Offline checks of the momentum + gold paper portfolio.   run: python -m unittest tests.test_momgold"""
import unittest

import numpy as np
import pandas as pd

from canslim import momgold as m

D = pd.bdate_range("2026-01-01", periods=8)
S = [f"S{i:02d}" for i in range(60)]


def flat(**paths):
    c = pd.DataFrame(100.0, index=D, columns=S)
    for s, p in paths.items():
        c[s] = p
    return c


GOLD = pd.DataFrame({"open": 50.0, "close": 50.0}, index=D)


class MomGold(unittest.TestCase):
    def go(self, picks, c=None, gold=GOLD, **k):
        c = flat() if c is None else c
        r = m.simulate(picks, k.pop("o", c), c, gold, **k)
        e = r["eq"]
        np.testing.assert_allclose(e.equity, e.cash + e.gold + e.stocks)
        self.assertGreater(e.cash.min(), -1e-6)
        return r, e.set_index("date")

    def test_buys_at_the_next_open_half_and_half(self):
        r, e = self.go({D[0]: S[:40]})
        self.assertEqual((e.n_pos[D[0]], e.n_pos[D[1]]), (0, 20))
        self.assertAlmostEqual(e.gold[D[1]] / e.stocks[D[1]], 1, delta=0.003)
        self.assertEqual({t["symbol"] for t in r["trades"]}, set(S[:20]))

    def test_kept_to_rank_40_then_sold(self):
        r, _ = self.go({D[0]: S[:40], D[3]: S[20:59] + ["S00"]})          # S00 is 40th: stays; the other 19 go
        held = {t["symbol"] for t in r["trades"] if t["status"] == "open"}
        self.assertEqual(held, {"S00", *S[20:39]})
        self.assertTrue(all(t["exit_date"] == D[4] for t in r["trades"] if t["status"] == "closed"))

    def test_profit_adds_up_with_trims(self):
        g0 = GOLD
        r, e = self.go({D[0]: S[:40], D[3]: S[:40]}, flat(S00=[100, 100, 600, 600, 600, 600, 660, 660]), g0)
        stocks = sum(t["pnl"] for t in r["trades"])
        self.assertAlmostEqual(e.equity.iloc[-1] - m.CAPITAL, stocks, delta=800)     # the rest is the 0.1% cost of gold
        self.assertAlmostEqual(e.stocks[D[4]] / e.equity[D[4]], 0.5, delta=0.01)

    def test_small_drift_is_left_alone(self):
        _, e = self.go({D[0]: S[:40], D[3]: S[:40]}, flat(S00=[100, 100, 150, 150, 150, 150, 150, 150]))
        self.assertAlmostEqual(e.stocks[D[4]], e.stocks[D[3]])

    def test_unfilled_buy_goes_to_gold_and_unfilled_sale_waits(self):
        c = flat()
        o = c.copy()
        o.loc[D[1], "S05"] = np.nan
        o.loc[D[4], "S00"] = np.nan
        r, e = self.go({D[0]: S[:40], D[3]: S[1:41]}, c, o=o)
        self.assertNotIn("S05", [t["symbol"] for t in r["trades"] if t["entry_date"] == D[1]])
        self.assertEqual([t["exit_date"] for t in r["trades"] if t["symbol"] == "S00"], [D[5]])

    def test_stock_that_dies_loses_half(self):
        c = flat()
        c.loc[D[3]:, "S00"] = np.nan
        r, _ = self.go({D[0]: S[:40]}, c, gone={"S00": D[2]})
        self.assertAlmostEqual([t["ret"] for t in r["trades"] if t["symbol"] == "S00"][0], -0.5, delta=0.01)

    def test_ranking_ignores_the_future_and_prefers_the_steady_climb(self):
        ix, rng = pd.bdate_range("2024-01-01", periods=420), np.random.default_rng(0)
        c = pd.DataFrame(100 * np.exp(np.cumsum(rng.normal(0, .01, (420, 60)), axis=0)), index=ix, columns=S)
        t = np.arange(420)
        c["S00"], c["S01"] = 100 * np.exp(.004 * t + .002 * (t % 2)), 100 * np.exp(.004 * t + .06 * (t % 2))
        v, d = c * 1e6, ix[300]
        a = m.ranking(c, v, d)
        self.assertEqual(a.symbol[0], "S00")
        c2 = c.copy()
        c2.loc[ix[301]:] *= rng.uniform(.1, 9, 60)
        self.assertEqual(list(a.symbol), list(m.ranking(c2, v, d).symbol))

    def test_first_trading_day_of_each_month(self):
        self.assertEqual(m.signal_days(pd.DatetimeIndex(["2026-09-30", "2026-10-01", "2026-10-05", "2026-11-02"])),
                         [pd.Timestamp(x) for x in ("2026-09-30", "2026-10-01", "2026-11-02")])


if __name__ == "__main__":
    unittest.main()
