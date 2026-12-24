"""Offline checks of the rating upgrades paper portfolio.   run: python -m unittest tests.test_upgrades"""
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from canslim import upgrades as u

D = pd.bdate_range("2025-01-01", periods=300)
S = [f"S{i:02d}" for i in range(30)]
GOLD = pd.DataFrame({"open": 50.0, "close": 50.0}, index=D)


def flat(**paths):
    c = pd.DataFrame(100.0, index=D, columns=S)
    for s, p in paths.items():
        c[s] = p
    return c


class Upgrades(unittest.TestCase):
    def go(self, sig, c=None, o=None, **k):
        c = flat() if c is None else c
        r = u.simulate(sig, c if o is None else o, c, GOLD, **k)
        np.testing.assert_allclose(r["eq"].equity, r["eq"].stocks + r["eq"].gold)
        return r

    def test_next_open_five_percent_rest_in_gold(self):
        r = self.go({D[3]: ["S01"]})
        self.assertEqual((r["eq"].n_pos[D[3]], r["eq"].n_pos[D[4]]), (0, 1))
        self.assertAlmostEqual(r["eq"].stocks[D[4]], 0.05, delta=0.001)

    def test_at_most_twenty_best_first(self):
        r = self.go({D[3]: S})
        self.assertEqual({t["symbol"] for t in r["trades"]}, set(S[:20]))

    def test_sold_after_248_sessions_and_a_halt_waits(self):
        o = flat()
        o.loc[D[4 + 249], "S01"] = np.nan
        t = self.go({D[3]: ["S01", "S02"]}, o=o)["trades"]
        got = {x["symbol"]: x["exit_date"] for x in t}
        self.assertEqual(got, {"S02": D[4 + 249], "S01": D[4 + 250]})

    def test_dead_stock_loses_half(self):
        c = flat()
        c.loc[D[50]:, "S01"] = np.nan
        t = self.go({D[3]: ["S01"]}, c, gone={"S01": D[49]})["trades"][0]
        self.assertAlmostEqual(t["ret"], -0.5, delta=0.01)

    def test_halves_start_equal_and_reset_monthly(self):
        a = pd.Series(np.linspace(1, 2, 60), index=D[:60])
        h = u.halves(a, a * 0 + 1)
        k = next(i for i in range(1, 60) if D[i].month != D[i - 1].month)
        self.assertGreater(h.a.iloc[k - 1], h.b.iloc[k - 1])
        self.assertAlmostEqual(h.a.iloc[k] / h.b.iloc[k], a.iloc[k] / a.iloc[k - 1])

    def test_filing_rule(self):
        rows = [("AAA", "Credit Rating", "ICRA has upgraded the rating"), ("BBB", "Updates", "CRISIL upgrades rating to AA"),
                ("CCC", "Updates", "upgradation of plant"), ("DDD", "Credit Rating", "reaffirmed"), ("AAA", "Credit Rating", "upgraded again")]
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "2025-01.json"
            f.write_text(json.dumps([{"symbol": s, "desc": d, "attchmntText": x, "an_dt": f"0{i + 1}-Jan-2025 10:00:00"} for i, (s, d, x) in enumerate(rows)]))
            d = u.filings([f])
        self.assertEqual(list(d.sym), ["AAA", "BBB", "AAA"])
        self.assertEqual(list(u.first_only(d).sym), ["AAA", "BBB"])

    def test_found_late_acts_late_or_never_and_is_stored_once(self):
        c = sqlite3.connect(":memory:")
        c.executescript(u.SCHEMA)
        C = flat()
        f = lambda s, i: pd.DataFrame({"sym": [s], "pub": [D[i] + pd.Timedelta(hours=21)], "txt": [""]})
        since = D[0]
        self.assertEqual(u.store_signals(c, C.iloc[:200], C.iloc[:200], f("S01", 150), since), 1)             # first build: same evening
        self.assertEqual(u.store_signals(c, C.iloc[:202], C.iloc[:202], f("S02", 200), since), 1)             # found the next evening
        self.assertEqual(u.store_signals(c, C.iloc[:210], C.iloc[:210], f("S03", 200), since), 1)             # 9 sessions late
        self.assertEqual(u.store_signals(c, C.iloc[:210], C.iloc[:210], f("S02", 205), since), 0)             # same company, 180 days
        got = u.act_days(c.execute("SELECT date, symbol, ret6, found FROM upgrade_signals").fetchall(), D)
        self.assertEqual(got, {D[150]: ["S01"], D[201]: ["S02"]})


if __name__ == "__main__":
    unittest.main()
