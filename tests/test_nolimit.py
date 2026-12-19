"""Offline checks of the no-limit experimental portfolio.

run: python -m unittest tests.test_nolimit
"""
import unittest

from canslim import nolimit as nl
from tests.test_picktrack import market

DAYS = [f"2026-01-{d:02d}" for d in range(5, 13)]
UP = {d: "CONFIRMED_UPTREND" for d in DAYS}
SYMS = [f"S{i}" for i in range(13)]


def flat(syms, price=100.0):
    return {s: {d: (price, price) for d in DAYS} for s in syms}


class NoLimit(unittest.TestCase):
    def adds_up(self, eq, trades):
        self.assertAlmostEqual(eq[-1]["equity"] - nl.CAPITAL, sum(t["pnl"] for t in trades), places=4)
        self.assertGreaterEqual(min(e["cash"] for e in eq), -1e-6)

    def test_holds_every_stock_that_passes(self):
        passing = {d: SYMS[:10] if i < 2 else SYMS for i, d in enumerate(DAYS)}   # 10 first, then 3 more
        eq, trades, buy, sell = nl.simulate(passing, UP, **market(flat(SYMS)))
        self.assertEqual({t["symbol"] for t in trades if t["status"] == "open"}, set(SYMS))
        self.assertEqual((buy, sell), ([], {}))
        late = [t for t in trades if t["symbol"] in SYMS[10:]]
        for t in late:
            self.assertAlmostEqual(t["invested"] / eq[1]["equity"], 1 / 13, delta=0.001)   # trims pay 0.3%
        self.adds_up(eq, trades)

    def test_sells_only_after_three_failing_scans(self):
        passing = {d: ["S0"] for d in DAYS}
        passing[DAYS[2]] = passing[DAYS[3]] = []                       # two misses: kept
        eq, trades, _, _ = nl.simulate(passing, UP, **market(flat(["S0"])))
        self.assertEqual([t["status"] for t in trades], ["open"])
        passing[DAYS[4]] = []                                          # third miss in a row: sold at the next open
        eq, trades, _, _ = nl.simulate(passing, UP, **market(flat(["S0"])))
        self.assertEqual((trades[0]["status"], trades[0]["exit_signal_date"], trades[0]["exit_date"]),
                         ("closed", DAYS[4], DAYS[5]))
        self.adds_up(eq, trades)

    def test_trailing_stop_waits_for_a_new_high(self):
        path = [100, 100, 120, 101, 101, 119, 121, 121]                 # up 20%, falls 15.8% from the top, recovers
        px = {"S0": {d: (float(p), float(p)) for d, p in zip(DAYS, path)}}
        passing, ex = {d: ["S0"] for d in DAYS}, nl.Exits(trail=0.15, wait_high=True)
        eq, trades, _, _ = nl.simulate(passing, UP, **market(px), ex=ex)
        first, again = trades
        self.assertEqual((first["why"], first["exit_signal_date"], first["exit_date"]), ("15% trailing stop", DAYS[3], DAYS[4]))
        self.assertEqual((again["signal_date"], again["entry_date"]), (DAYS[6], DAYS[7]))   # 119 is not enough, 121 is
        self.adds_up(eq, trades)
        self.assertAlmostEqual(nl.sell_below({"entry": 100.0, "peak": 120.0}, ex), 102.0)
        self.assertAlmostEqual(nl.sell_below({"entry": 100.0, "peak": 101.0}, ex), 92.0)     # the 8% stop is higher
        eq, trades, _, _ = nl.simulate(passing, UP, **market(px), ex=nl.Exits(trail=0.15))
        self.assertEqual(trades[1]["entry_date"], DAYS[5])               # without the wait: straight back in

    def test_stop_and_market(self):
        px = flat(["S0"])
        for d in DAYS[2:]:
            px["S0"][d] = (91.0, 91.0)
        eq, trades, _, _ = nl.simulate({d: ["S0"] for d in DAYS}, {**UP, **{d: "CORRECTION" for d in DAYS[2:]}}, **market(px))
        self.assertEqual([(t["why"], t["exit_date"]) for t in trades], [("8% stop", DAYS[3])])   # and not bought back
        self.adds_up(eq, trades)
        eq, trades, buy, _ = nl.simulate({d: ["S0"] for d in DAYS}, {d: "CORRECTION" for d in DAYS}, **market(px))
        self.assertEqual((trades, buy), ([], []))


if __name__ == "__main__":
    unittest.main()
