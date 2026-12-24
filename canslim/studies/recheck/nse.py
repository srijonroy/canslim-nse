"""Prices straight from NSE's daily files, own code. Every stock that ever traded, incl. dead ones, with NSE's previous close.
usage: python nse.py OUTDIR            -> OUTDIR/y<year>.parquet  (one process per year)"""
import glob
import io
import os
import sys
import urllib.request
import zipfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import pandas as pd

NAMES = {"TckrSymb": "sym", "SYMBOL": "sym", "SctySrs": "series", "SERIES": "series", "ISIN": "isin", "OpnPric": "open", "OPEN": "open", "HghPric": "high", "HIGH": "high",
         "LwPric": "low", "LOW": "low", "ClsPric": "close", "CLOSE": "close", "PrvsClsgPric": "prev", "PREVCLOSE": "prev", "TtlTradgVol": "volume", "TOTTRDQTY": "volume",
         "TtlTrfVal": "value", "TOTTRDVAL": "value", "OPEN_PRICE": "open", "HIGH_PRICE": "high", "LOW_PRICE": "low", "CLOSE_PRICE": "close", "PREV_CLOSE": "prev",
         "TTL_TRD_QNTY": "volume", "TURNOVER_LACS": "lacs", "DATE1": "DATE1"}
FULL = "https://nsearchives.nseindia.com/products/content/sec_bhavdata_full_{:%d%m%Y}.csv"


def tidy(raw, d):
    x = pd.read_csv(io.BytesIO(raw), dtype=str, skipinitialspace=True)
    x.columns = [c.strip() for c in x.columns]
    x = x[[c for c in x.columns if c in NAMES]].rename(columns=NAMES)
    x = x[x.series.str.strip().isin(["EQ", "BE", "BZ"])]
    for c in x.columns.difference(["sym", "series", "isin", "DATE1"]):
        x[c] = pd.to_numeric(x[c], errors="coerce")
    if "lacs" in x:
        x["value"] = x.pop("lacs") * 1e5
    if "isin" not in x:
        x["isin"] = None
    x["date"] = pd.to_datetime(x.pop("DATE1").str.strip(), format="%d-%b-%Y") if "DATE1" in x else pd.Timestamp(d)      # on holidays NSE serves the previous day's file
    x["sym"], x["series"] = x.sym.str.strip().str.replace("&", "and"), x.series.str.strip()
    return x


def year(a):
    y, out = a
    parts = []
    for f in sorted(glob.glob(f"data/bhavcopy/{y}/*.csv.zip")):
        with zipfile.ZipFile(f) as z:
            parts.append(tidy(z.read(z.namelist()[0]), os.path.basename(f)[:8]))
    extra = {2020: ["2020-02-01"], 2025: ["2025-02-01"], 2026: ["2026-02-01", "2026-11-08"]}.get(y, [])      # budget-day sessions missing from data/bhavcopy
    if extra:                                                      # and the days after the last stored bhavcopy
        def get(d):
            try:
                return tidy(urllib.request.urlopen(urllib.request.Request(FULL.format(d), headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/128.0"}), timeout=40).read(), d)
            except Exception:
                return None
        with ThreadPoolExecutor(3) as ex:
            parts += [p for p in ex.map(get, [pd.Timestamp(d) for d in extra] + (list(pd.bdate_range(parts[-1].date.iloc[0] + pd.Timedelta(days=1), "2026-12-23")) if y == 2026 else [])) if p is not None]
    r = pd.concat(parts, ignore_index=True).drop_duplicates(["date", "sym", "series"], keep="first")
    r.to_parquet(f"{out}/y{y}.parquet", index=False)
    return f"{y}: {r.date.nunique()} days to {r.date.max().date()}, {len(r)} rows"


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    with ProcessPoolExecutor(5) as ex:
        for m in ex.map(year, [(y, sys.argv[1]) for y in (map(int, sys.argv[2:]) if sys.argv[2:] else range(2026, 2009, -1))]):
            print(m, flush=True)
