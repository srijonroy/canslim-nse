"""Offline checks of the picks portfolio: holdings must equal the list, and the money must add up.

run: python -m unittest tests.test_picktrack
"""
import unittest

import pandas as pd

from canslim import picktrack as pt

DAYS = ["2026-01-05", "2026-01-06", "2026-01-07", "2026-01-08"]


def market(px: dict):
    """px: {symbol: {day: (open, close)}} -> the opens / closes functions simulate() needs."""
    def opens(s, after):
        for d in sorted(px[s]):
            if d > after:
                return pd.Timestamp(d), px[s][d][0]
        return None

    def closes(s, d):
        return px[s][max(x for x in px[s] if x <= d)][1]
    return {"opens": opens, "closes": closes}


FLAT = {s: {d: (100.0, 100.0) for d in DAYS} for s in "ABC"}


class PicksPortfolio(unittest.TestCase):
    def test_holdings_follow_the_list(self):
        lists = dict(zip(DAYS, (["A", "B"], ["B", "C"], ["B", "C"], ["C"])))
        eq, trades, pending = pt.simulate(lists, **market(FLAT))
        self.assertEqual({t["symbol"] for t in trades if t["status"] == "open"}, {"B", "C"})
        self.assertEqual([t["symbol"] for t in trades if t["status"] == "closed"], ["A"])
        self.assertEqual(pending, {"B": "SELL"})           # left the list at the last close, sold at the next open
        self.assertEqual([e["n_pos"] for e in eq], [0, 2, 2, 2])

    def test_money_adds_up(self):
        px = {"A": {DAYS[0]: (100, 100), DAYS[1]: (100, 110), DAYS[2]: (120, 120), DAYS[3]: (120, 120)}}
        eq, trades, _ = pt.simulate(dict(zip(DAYS, (["A"], [], [], []))), **market(px))
        slot = pt.CAPITAL / pt.N
        want = slot * (1 - pt.COST) * 1.2 * (1 - pt.COST)
        self.assertAlmostEqual(trades[0]["value"], want, places=4)
        self.assertAlmostEqual(eq[-1]["equity"], pt.CAPITAL - slot + want, places=4)
        self.assertAlmostEqual(eq[-1]["equity"] - pt.CAPITAL, sum(t["pnl"] for t in trades), places=4)

    def test_new_pick_gets_a_full_slot(self):
        syms = list("ABCDEFGHIJ")                         # ten full slots; A triples, B crashes and leaves, K joins
        px = {s: {d: (100.0, 100.0) for d in DAYS} for s in syms + ["K"]}
        px["A"][DAYS[2]] = px["A"][DAYS[3]] = (300.0, 300.0)
        px["B"][DAYS[2]] = px["B"][DAYS[3]] = (20.0, 20.0)
        px["A"][DAYS[1]], px["B"][DAYS[1]] = (100.0, 300.0), (100.0, 20.0)
        new = ["A"] + syms[2:] + ["K"]
        eq, trades, _ = pt.simulate(dict(zip(DAYS, (syms, new, new, new))), **market(px))
        k = next(t for t in trades if t["symbol"] == "K")
        b_sale_cost = 1000 * (1 - pt.COST) * 20 * pt.COST   # B is sold first; a slot is 1/10 of what is left after that
        self.assertAlmostEqual(k["invested"], (eq[1]["equity"] - b_sale_cost) / pt.N, places=4)
        self.assertGreaterEqual(min(e["cash"] for e in eq), -1e-6)
        self.assertAlmostEqual(eq[-1]["equity"] - pt.CAPITAL, sum(t["pnl"] for t in trades), places=4)

    def test_no_price_yet_means_no_trade(self):
        px = {"A": {DAYS[0]: (100, 100)}}
        _, trades, pending = pt.simulate(dict(zip(DAYS[:2], (["A"], ["A"]))), **market(px))
        self.assertEqual((trades, pending), ([], {"A": "BUY"}))


if __name__ == "__main__":
    unittest.main()
