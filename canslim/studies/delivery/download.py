"""NSE's daily delivery files (MTO_ddmmyyyy.DAT, 2006 on) -> data/delivery/<year>.parquet: date, sym, traded, deliv (EQ, BE, BZ added up).
Resumable: only days missing from the year's file are fetched. Trading days = the days that have a bhavcopy, then weekdays.
usage: python -m canslim.studies.delivery.download FIRSTYEAR LASTYEAR"""
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
OUT, BHAV = ROOT / "data" / "delivery", ROOT / "data" / "bhavcopy"
URL = "https://nsearchives.nseindia.com/archives/equities/mto/MTO_{:%d%m%Y}.DAT"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0 Safari/537.36"}


def day(d):
    for k in range(3):
        try:
            t = urllib.request.urlopen(urllib.request.Request(URL.format(d), headers=UA), timeout=30).read().decode("latin1")
            r = [x.split(",") for x in t.splitlines() if x.startswith("20,")]
            return d, [(x[2].strip(), float(x[4]), float(x[5])) for x in r if len(x) >= 7 and x[3].strip() in ("EQ", "BE", "BZ")]
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return d, None
        except Exception:
            pass
    return d, "failed"


def year(y):
    f = OUT / f"{y}.parquet"
    old = pd.read_parquet(f) if f.exists() else None
    days = [pd.Timestamp(x.name[:8]) for x in sorted((BHAV / str(y)).glob("*.csv.zip"))]
    last = days[-1] if days else pd.Timestamp(f"{y}-01-01")
    if y == pd.Timestamp.now().year:
        days += list(pd.bdate_range(last + pd.Timedelta(days=1), pd.Timestamp.now().normalize() - pd.Timedelta(days=0 if pd.Timestamp.now().hour >= 20 else 1)))
    have = set(old.date) if old is not None else set()
    todo = [d for d in days if d not in have]
    with ThreadPoolExecutor(6) as ex:
        res = list(ex.map(day, todo))
    rows = [(d, *x) for d, r in res if isinstance(r, list) for x in r]
    if rows:
        new = pd.DataFrame(rows, columns=["date", "sym", "traded", "deliv"]).groupby(["date", "sym"], as_index=False).sum()
        pd.concat([old, new]).sort_values(["date", "sym"]).to_parquet(f, index=False)
    print(y, "days", len(days), "fetched", sum(isinstance(r, list) for _, r in res), "no file", sum(r is None for _, r in res), "failed", sum(r == "failed" for _, r in res), flush=True)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for y in range(int(sys.argv[1]), int(sys.argv[2]) + 1):
        year(y)
