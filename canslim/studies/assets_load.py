"""Daily total-return-ish series for other assets from NSE bhavcopies (2007+), split-proof via NSE's PREVCLOSE."""
import glob
import sys
import time

import numpy as np
import pandas as pd

ROOT = "C:/Project/asd/data/bhavcopy"
OUT = r"C:\Project\asd\data\tune\diversify\assets_daily.parquet"
WANT = {"GOLDBEES", "SILVERBEES", "N100", "MON100", "HNGSNGBEES", "NIFTYBEES", "JUNIORBEES"}
t0 = time.time()
rows = []
for y in range(2007, 2027):
    files = sorted(glob.glob(f"{ROOT}/{y}/*.zip")) + sorted(glob.glob(f"{ROOT}/{y}/*.csv"))
    n0 = len(rows)
    for f in files:
        try:
            d = pd.read_csv(f)
        except Exception:
            continue
        if "SYMBOL" in d.columns:
            d = d[d.SYMBOL.isin(WANT) & (d.SERIES == "EQ")]
            date = pd.to_datetime(d.TIMESTAMP, format="%d-%b-%Y", errors="coerce")
            rows += list(zip(date, d.SYMBOL, d.CLOSE.astype(float), d.PREVCLOSE.astype(float)))
        elif "TckrSymb" in d.columns:
            d = d[d.TckrSymb.isin(WANT) & (d.SctySrs == "EQ")]
            date = pd.to_datetime(d.TradDt, errors="coerce")
            rows += list(zip(date, d.TckrSymb, d.ClsPric.astype(float), d.PrvsClsgPric.astype(float)))
    print(f"[{time.time()-t0:4.0f}s] {y}: {len(files)} files, {len(rows)-n0} rows", flush=True)
D = pd.DataFrame(rows, columns=["date", "sym", "close", "prev"]).dropna()
D["sym"] = D.sym.replace({"N100": "NASDAQ100", "MON100": "NASDAQ100"})
D = D.drop_duplicates(["date", "sym"]).sort_values("date")
D["ret"] = D.close / D.prev - 1
# guard against any remaining corporate-action prints (ETFs never move 25% in a day)
D.loc[D.ret.abs() > 0.25, "ret"] = 0.0
R = D.pivot(index="date", columns="sym", values="ret")
R.to_parquet(OUT)
print("saved", R.shape, R.index.min(), R.index.max(), flush=True)
print(R.notna().sum().to_string())
