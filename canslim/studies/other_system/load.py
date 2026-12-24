"""Every NSE stock 2005+ from the bhavcopies, with NSE's PREVCLOSE. usage: python load.py OUTDIR"""
import sys, zipfile, glob, os
from concurrent.futures import ProcessPoolExecutor
import pandas as pd
NEW = {"TckrSymb": "SYMBOL", "SctySrs": "SERIES", "OpnPric": "OPEN", "ClsPric": "CLOSE", "PrvsClsgPric": "PREVCLOSE", "TtlTrfVal": "TOTTRDVAL"}
KEEP = {"EQ", "BE", "BZ"}; ETF = {"GOLDBEES"}
def year(a):
    y, out = a; parts = []; bad = []
    for f in sorted(glob.glob(f"data/bhavcopy/{y}/*.csv.zip")):
        try:
            with zipfile.ZipFile(f) as z, z.open(z.namelist()[0]) as h:
                x = pd.read_csv(h, dtype=str)
        except Exception as e:
            bad.append((os.path.basename(f), str(e)[:60])); continue
        x.columns = [c.strip() for c in x.columns]; x = x.rename(columns=NEW); x["SERIES"] = x.SERIES.str.strip()
        x = x[x.SERIES.isin(KEEP)]
        d = pd.DataFrame({"date": pd.Timestamp(os.path.basename(f)[:8]), "sym": x.SYMBOL.str.strip(), "series": x.SERIES,
                          "isin": x["ISIN"].str.strip() if "ISIN" in x else None})
        for k, c in (("open", "OPEN"), ("close", "CLOSE"), ("prev", "PREVCLOSE"), ("value", "TOTTRDVAL")):
            d[k] = pd.to_numeric(x[c], errors="coerce").astype("float32")
        parts.append(d)
    pd.concat(parts, ignore_index=True).to_parquet(f"{out}/{y}.parquet"); return y, len(parts), bad
if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    with ProcessPoolExecutor(5) as ex:
        for r in ex.map(year, [(y, sys.argv[1]) for y in range(2005, 2027)]): print(*r, flush=True)
