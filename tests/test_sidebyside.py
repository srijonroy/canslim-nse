"""All systems side by side (canslim/sidebyside.py), on the real database, read only. Run: python tests/test_sidebyside.py"""
import sqlite3
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from canslim import db, sidebyside as S  # noqa: E402

c = sqlite3.connect(f"file:{Path(db.DB).as_posix()}?mode=ro", uri=True)
W = pd.read_sql("SELECT * FROM sidebyside", c).pivot(index="date", columns="name", values="value")


def test_same_start_same_days():
    assert set(W.columns) == set(S.SYSTEMS + S.REFS)
    assert (W.iloc[0] == 1_000_000).all() and W.index[0] == "2025-12-31"
    assert W.notna().all().all(), W.isna().sum().to_dict()


def test_up_to_the_latest_scan():
    assert W.index[-1] == c.execute("SELECT MAX(date) FROM snapshot").fetchone()[0]


def test_equal_to_the_systems_own_tables():
    a = pd.read_sql("SELECT date, unit FROM thisyear_equity", c, index_col="date").unit * 1e6
    m = pd.read_sql("SELECT date, equity, sys_equity FROM newmix_equity", c, index_col="date")
    assert (W[S.OURS] - a).abs().max() < 1e-6 and (W[S.MIX] - m.equity).abs().max() < 1e-6 and (W[S.GAPS] - m.sys_equity).abs().max() < 1e-6
    j = pd.read_sql("SELECT date, unit FROM strongjump_equity", c, index_col="date").unit * 1e6
    assert (W[S.JUMPS] - j).abs().max() < 1e-6
    h = pd.read_sql("SELECT date, unit FROM holdlonger_equity", c, index_col="date").unit * 1e6
    assert (W[S.LATER] - h).abs().max() < 1e-6


if __name__ == "__main__":
    for n, f in sorted(globals().copy().items()):
        if n.startswith("test_"):
            f()
            print("ok", n)
