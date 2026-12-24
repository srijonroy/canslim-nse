"""Offline checks of the portfolio that fills empty slots with earnings gap-ups.

run: python -m unittest tests.test_gapfill
"""
import sqlite3
import unittest

import pandas as pd

from canslim import gapfill as gf
from tests.test_picktrack import market

DAYS = [f"2026-01-{d:02d}" for d in range(5, 13)]
UP = {d: "CONFIRMED_UPTREND" for d in DAYS}
DOWN = {d: "CORRECTION" for d in DAYS}
IND = lambda s, d: None
CS = [f"S{i}" for i in range(10)]


def flat(syms, **paths):
    px = {s: {d: (100.0, 100.0) for d in DAYS} for s in syms}
    for s, p in paths.items():
        px[s] = {d: (float(x), float(x)) for d, x in zip(DAYS, p)}
    return market(px)


class GapFill(unittest.TestCase):
    def go(self, passing, gaps, px, state=UP):
        r = gf.simulate(passing, state, IND, gaps, **px)
        self.assertAlmostEqual(r["eq"][-1]["equity"] - gf.CAPITAL, sum(t["pnl"] for t in r["trades"]), places=4)
        self.assertLessEqual(max(e["n_pos"] for e in r["eq"]), gf.N)
        return r, {t["symbol"]: t for t in r["trades"]}

    def test_gap_up_fills_an_empty_slot_even_in_a_correction(self):
        r, t = self.go({d: [] for d in DAYS}, {DAYS[1]: ["G"]}, flat(["G"]), DOWN)
        self.assertEqual((t["G"]["entry_date"], t["G"]["kind"], t["G"]["status"]), (DAYS[2], "gap-up", "open"))

    def test_can_slim_takes_the_slot_back(self):
        passing = {d: CS[:9] if i < 4 else CS for i, d in enumerate(DAYS)}
        r, t = self.go(passing, {DAYS[0]: ["G"]}, flat(CS + ["G"]))
        self.assertEqual((t["G"]["why"], t["G"]["exit_date"]), ("gave its slot to a CAN SLIM stock", DAYS[5]))
        self.assertEqual(t["S9"]["entry_date"], DAYS[5])

    def test_new_money_pays_for_a_picked_stock(self):
        px = flat(CS + ["S10"], S0=[100, 100, 300, 300, 300, 300, 300, 300], S1=[100, 100, 20, 20, 20, 20, 20, 20])
        passing = {d: CS + ["S10"] for d in DAYS}
        old, new = (gf.simulate(passing, UP, IND, {}, **px, top_from=x) for x in (None, DAYS[0]))
        have = lambda r: {t["symbol"]: t for t in r["trades"] if t["status"] == "open"}
        self.assertNotIn("S10", have(old))
        e = new["eq"][-1]
        self.assertAlmostEqual(have(new)["S10"]["invested"], new["eq"][2]["unit"] * gf.CAPITAL / gf.N, places=2)
        self.assertGreater(e["added"], gf.CAPITAL)
        self.assertAlmostEqual(e["equity"] - e["added"], sum(t["pnl"] for t in new["trades"]), places=4)
        self.assertLessEqual(max(x["n_pos"] for x in new["eq"]), gf.N)
        late = gf.simulate(passing, UP, IND, {}, **px, top_from=DAYS[-1])
        self.assertEqual((old["eq"], old["trades"]), (late["eq"], late["trades"]))

    def test_no_room_means_no_gap_up(self):
        r, t = self.go({d: CS for d in DAYS}, {DAYS[0]: ["G"], DAYS[3]: ["G"]}, flat(CS + ["G"]))
        self.assertNotIn("G", t)

    def test_stop_trailing_stop_and_waiting_time(self):
        gaps = {DAYS[0]: ["A", "B"], DAYS[5]: ["A"]}
        r, t = self.go({d: [] for d in DAYS}, gaps, flat([], A=[100, 100, 91, 91, 91, 91, 91, 91], B=[100, 100, 150, 113, 112, 112, 112, 112]))
        self.assertEqual((t["A"]["why"], t["A"]["exit_date"]), ("8% stop", DAYS[3]))
        self.assertEqual((t["B"]["why"], t["B"]["exit_date"]), ("25% below its high", DAYS[5]))
        self.assertEqual(len(r["trades"]), 2)                     # A signals again too soon after its sale

    def test_gap_up_becomes_a_can_slim_holding(self):
        passing = {d: ["G"] if i == 3 else [] for i, d in enumerate(DAYS)}
        r, t = self.go(passing, {DAYS[0]: ["G"]}, flat(["G"]))
        self.assertEqual((t["G"]["bought_as"], t["G"]["kind"], t["G"]["why"], t["G"]["exit_date"]),
                         ("gap-up", "CAN SLIM", "fails a rule (3 scans in a row)", DAYS[7]))

    def test_signal_rule_and_late_signals(self):
        i = pd.bdate_range("2025-10-01", periods=70)
        one = lambda x, s=("G", "X"): pd.DataFrame({k: [float(x)] * 70 for k in s}, index=i)
        P = {"open": one(100), "close": one(100), "volume": one(1000)}
        for s in "GX":                                         # both jump the same way; only G has just reported
            P["open"].loc[i[60], s], P["close"].loc[i[60], s], P["volume"].loc[i[60], s] = 104, 108, 4000
        fund = {"G": {"q": pd.DataFrame({"known": [i[59]]}), "industry": "Tea"}, "X": {"q": pd.DataFrame({"known": [i[30]]})}}
        U, rs = one(1).astype(bool), one(0.5)
        c = sqlite3.connect(":memory:")
        self.assertEqual(gf.store_signals(c, P, U, rs, fund, i[58:63], found=f"{i[62]:%Y-%m-%d}"), 1)
        gf.store_signals(c, P, U, rs, fund, i[58:63], found=f"{i[63]:%Y-%m-%d}")      # a later run keeps the first date
        self.assertEqual(c.execute("SELECT date, symbol, found FROM gap_signals").fetchall(),
                         [(f"{i[60]:%Y-%m-%d}", "G", f"{i[62]:%Y-%m-%d}")])
        c.close()


if __name__ == "__main__":
    unittest.main()
