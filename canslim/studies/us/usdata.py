"""US stocks, daily, 2016 on (Alpaca, all listed companies incl. those that stopped trading): builds the tables and checks them BEFORE any test.
usage: python -m canslim.studies.us.usdata OUT.npz"""
import glob
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

AL = "data/daytrade/alpaca"


def load(kind):
    F = sorted(glob.glob(f"{AL}/{kind}/*.parquet"))
    with ThreadPoolExecutor(8) as ex:
        L = list(ex.map(lambda p: pd.read_parquet(p, columns=["sym", "t", "o", "c", "v"]), F))
    d = pd.concat([x for x in L if len(x)], ignore_index=True)
    d["t"] = pd.to_datetime(d.t.str[:10])
    return d


def wide(d, days, syms):
    i, j = days.get_indexer(d.t), pd.Index(syms).get_indexer(d.sym)
    out = {}
    for k in ("o", "c", "v"):
        m = np.full((len(days), len(syms)), np.nan, np.float32)
        m[i, j] = d[k].values
        out[k] = m
    return out


if __name__ == "__main__":
    s, r = load("daily_split"), load("daily_raw")
    print("rows split / raw", len(s), len(r), "| repeated rows", int(s.duplicated(["sym", "t"]).sum()), int(r.duplicated(["sym", "t"]).sum()))
    s, r = s.drop_duplicates(["sym", "t"]), r.drop_duplicates(["sym", "t"])
    n = s.groupby("t").size()
    days = pd.DatetimeIndex(n[n > 1000].index)
    print("days", len(days), days[0].date(), "to", days[-1].date(), "| odd dates dropped", int((n <= 1000).sum()))
    s, r = s[s.t.isin(days)], r[r.t.isin(days)]
    syms = np.array(sorted(s.sym.unique()))
    S, R = wide(s, days, syms), wide(r, days, syms)
    np.savez(sys.argv[1], days=days.values, syms=syms.astype(str), O=S["o"], C=S["c"], V=S["v"], RC=R["c"], RV=R["v"])
    print("tables", S["c"].shape)
