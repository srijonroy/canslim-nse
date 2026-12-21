"""Gap filling and the no-carry-over rule (2026-12-21)."""
import unittest

import numpy as np
import pandas as pd

from canslim import data, factors


def _empty():
    return pd.Series(dtype=float, index=pd.DatetimeIndex([]))


def _q(np_vals, start="2020-03-31", span=None):
    idx = pd.date_range(start, periods=len(np_vals), freq="QE")
    q = pd.DataFrame({"sales": [v if v is None else 100.0 for v in np_vals]}, index=idx, dtype=float)
    q["npm"] = [np.nan if v is None else v for v in np_vals]
    q["np"] = q.sales * q.npm / 100
    q["known"] = idx + pd.Timedelta(days=45)
    q["span"] = data._spans(q.sales) if span is None else span
    return q


class TestSpans(unittest.TestCase):
    def test_half_yearly_run(self):
        s = pd.Series([10, None, 12, None, 14, None, 16], dtype=float,
                      index=pd.date_range("2022-03-31", periods=7, freq="QE"))
        self.assertEqual(data._spans(s).tolist(), [6, 3, 6, 3, 6, 3, 6])

    def test_lone_hole_is_not_half_year(self):
        s = pd.Series([10, 11, 12, None, 14, 15, 16], dtype=float,
                      index=pd.date_range("2022-03-31", periods=7, freq="QE"))
        self.assertEqual(data._spans(s).tolist(), [3] * 7)


class TestNoCarryOver(unittest.TestCase):
    def test_unknown_growth_stays_unknown(self):
        # the hole sits 3 years before the last 3 results; the result before those has a valid figure,
        # which the old code carried forward
        vals = [10.0] * 6 + [None, None, None] + [10.0] * 4 + [30.0] * 8
        q0 = _q(vals)
        self.assertEqual(len(q0), 21)
        q = _q(vals)
        f = {"X": {"q": q, "a_np": _empty(), "equity": _empty(), "inst": _empty()}}
        ev = factors.fundamental_events(f)
        last = q.index[-1]
        P = factors.fundamental_panel(ev, pd.DatetimeIndex([q.known.iloc[-1] + pd.Timedelta(days=1)]), ["ttm_cagr3"])
        self.assertTrue(np.isnan(P["ttm_cagr3"]["X"].iloc[0]))

    def test_yearly_estimate_fills_three_years_back(self):
        vals = [None] * 12 + [20.0] * 8
        q = _q(vals)
        a = pd.Series({pd.Timestamp("2020-03-31"): 40.0, pd.Timestamp("2021-03-31"): 40.0,
                       pd.Timestamp("2022-03-31"): 40.0, pd.Timestamp("2023-03-31"): 40.0})
        f = {"X": {"q": q, "a_np": a, "equity": _empty(), "inst": _empty()}}
        ev = factors.fundamental_events(f)
        v = ev["X"]["ttm_cagr3"].dropna()
        self.assertTrue(len(v) > 0)
        self.assertAlmostEqual(v.iloc[0], ((80 / 40) ** (1 / 3) - 1) * 100, places=3)


class TestResidual(unittest.TestCase):
    def test_one_missing_quarter_from_year_total(self):
        idx = pd.date_range("2025-06-30", periods=4, freq="QE")
        q = pd.DataFrame({"sales": [100.0, 100.0, np.nan, 100.0], "npm": [10.0, 10.0, np.nan, 10.0]}, index=idx)
        q["src"] = "screener"
        d = {"annual": {"Sales": {"Mar 2026": 440.0}, "Net Profit": {"Mar 2026": 50.0}}, "quarters": {}}
        out = data._fill_gaps(q, d)
        r = out.loc["2025-12-31"]
        self.assertEqual(r.src, "annual_residual")
        self.assertAlmostEqual(r.sales, 140.0)
        self.assertAlmostEqual(r.sales * r.npm / 100, 20.0)


if __name__ == "__main__":
    unittest.main()
