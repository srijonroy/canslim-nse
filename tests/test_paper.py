"""Offline checks of the paper portfolio's rules.   run: python -m unittest tests.test_paper"""
import unittest

import pandas as pd

from canslim import paper

D = [f"{d:%Y-%m-%d}" for d in pd.bdate_range("2026-01-01", periods=8)]
S = [f"S{i:02d}" for i in range(14)]
UP = dict.fromkeys(D, "CONFIRMED_UPTREND")


def snap(names):
    f = pd.DataFrame({"sys_rank": range(1, len(names) + 1), "n_fail": 0, "industry": names}, index=names)
    return lambda d: f


def go(price=lambda s, d: 100.0, market=UP, lists=None, **kw):
    lists = lists or {d: S[:13] for d in D}
    return paper.simulate(D, market, snap(S), lists,
                          lambda s, d: (pd.Timestamp(D[D.index(d) + 1]), price(s, D[D.index(d) + 1])) if d != D[-1] else None,
                          price, **kw)


class Follow(unittest.TestCase):
    def held(self, r):
        return {t["symbol"] for t in r["trades"] if t["status"] == "open"}

    def test_old_rule_stops_at_ten(self):
        r = go(follow_from=None)
        self.assertEqual(len(self.held(r)), 10)
        self.assertEqual(r["eq"][-1]["added"], paper.CAPITAL)

    def test_whole_list_is_held(self):
        self.assertEqual(self.held(go(follow_from=D[2])), set(S[:13]))
        self.assertEqual(self.held(go(follow_from=D[0])), set(S[:13]))

    def test_added_money_is_not_profit(self):
        e = go(follow_from=D[2])["eq"][-1]                       # flat prices: only the 0.3% cost is lost
        self.assertGreater(e["added"], paper.CAPITAL * 1.25)
        self.assertLess(e["unit"], 1)
        self.assertGreater(e["unit"], .99)

    def test_unit_follows_prices(self):
        up = lambda s, d: 100.0 * (1.1 if d == D[-1] else 1)
        a, b = (go(price=up, follow_from=D[2])["eq"][i]["unit"] for i in (-2, -1))
        self.assertAlmostEqual(b / a, 1.1, places=6)

    def test_no_buys_in_a_correction(self):
        self.assertEqual(self.held(go(market=dict.fromkeys(D, "CORRECTION"), follow_from=D[0])), set())

    def test_stock_that_leaves_the_list_is_kept(self):
        L = {d: S[:13] if d < D[4] else S[1:14] for d in D}
        self.assertEqual(self.held(go(lists=L, follow_from=D[0])), set(S))


class NewMoney(unittest.TestCase):
    """top_from: a picked stock is never skipped or cut for lack of cash (user, 2026-12-24)."""
    # from the fourth day S00 is worth three times as much and S01 a fifth: S01 is stopped out and its money doesn't pay a full slot
    price = staticmethod(lambda s, d: {"S00": 300.0, "S01": 20.0}.get(s, 100.0) if D.index(d) >= 3 else 100.0)

    def held(self, r):
        return {t["symbol"]: t for t in r["trades"] if t["status"] == "open"}

    def test_picked_stock_is_bought_with_new_money(self):
        old, new = go(price=self.price), go(price=self.price, top_from=D[0])
        self.assertNotIn("S10", self.held(old))
        h, e = self.held(new)["S10"], new["eq"][-1]
        self.assertAlmostEqual(h["shares"] * h["entry"] / (1 - paper.COST), new["eq"][3]["unit"] * paper.CAPITAL / paper.N, places=2)
        self.assertGreater(e["added"], paper.CAPITAL)
        self.assertLessEqual(max(x["n_pos"] for x in new["eq"]), paper.N)

    def test_new_money_is_not_profit(self):
        r = go(price=self.price, top_from=D[0])
        gain = sum(t["shares"] * (t["exit"] * (1 - paper.COST * (t["status"] == "closed")) - t["entry"] / (1 - paper.COST)) for t in r["trades"])
        self.assertAlmostEqual(r["eq"][-1]["equity"] - r["eq"][-1]["added"], gain, places=2)
        self.assertAlmostEqual(r["eq"][-1]["unit"], r["eq"][3]["unit"], delta=.002)          # flat after day four: only costs

    def test_nothing_changes_before_it_starts(self):
        a, b = go(price=self.price), go(price=self.price, top_from=D[-1])
        self.assertEqual((a["eq"], a["trades"]), (b["eq"], b["trades"]))


if __name__ == "__main__":
    unittest.main()
