"""Which equity mutual funds beat the market most consistently (user, 2026-12-21).

Source: api.mfapi.in (free, AMFI NAVs). One plan per scheme: Direct Plan, Growth option (exists since Jan 2013).
Consistency, fixed before looking:
  windows   every month end from Jan 2016 to now, the fund's 3-year return vs the Nifty 500 + 1.3% dividends a year
  beat      share of those windows in which the fund was ahead
  excess    median lead (fund 3-year CAGR minus benchmark 3-year CAGR), percentage points a year
  only funds with NAVs from Dec 2013 or earlier (at least 9.5 years of 3-year windows; most from Jan 2013)
Caveat: funds that were closed or merged away are not in the list (survivors only), so the list looks better than
the funds investors could have picked in 2016. Past consistency is a weak guide to the future.

usage: python -m canslim.mfrank            (fetch missing NAVs, then rank; writes data/funds/mf_rank.csv)
"""
import json
import re
import time

import numpy as np
import pandas as pd
import requests

from canslim.data import ROOT

API = "https://api.mfapi.in/mf"
OUT = ROOT / "data" / "funds" / "mf"
RANK = ROOT / "data" / "funds" / "mf_rank.csv"
EQUITY = re.compile(r"small|mid|flexi|multi|large|focus|value|contra|elss|tax|bluechip|opportunit|equity|growth fund|"
                    r"dividend yield|business cycle|quant", re.I)
SKIP = re.compile(r"idcw|dividend option|payout|bonus|index|etf|fof|fund of fund|debt|bond|liquid|arbitrage|hybrid|"
                  r"balanced|savings|gilt|overnight|money market|credit|duration|nifty|sensex", re.I)
_s = requests.Session()
_s.headers["User-Agent"] = "Mozilla/5.0 research script"


def candidates() -> list:
    L = _s.get(API, timeout=120).json()
    return [x for x in L if "direct" in x["schemeName"].lower() and "growth" in x["schemeName"].lower()
            and EQUITY.search(x["schemeName"]) and not SKIP.search(x["schemeName"])]


def fetch(code: int):
    """NAV history of one scheme, cached for 7 days. The API allows 300 requests a minute: stay at ~4 a second."""
    f = OUT / f"{code}.json"
    if f.exists() and time.time() - f.stat().st_mtime < 7 * 86400:
        j = json.loads(f.read_text(encoding="utf-8"))
        if "data" in j:
            return j
    for i in range(5):
        try:
            time.sleep(0.25)
            j = _s.get(f"{API}/{code}", timeout=60).json()
            if "data" not in j:                                     # rate limit or error: wait, never store it
                time.sleep(30 * (i + 1))
                continue
            f.write_text(json.dumps(j), encoding="utf-8")
            return j
        except Exception:
            time.sleep(2 * (i + 1))
    return None


def monthly(j) -> pd.Series:
    d = pd.DataFrame(j["data"])
    s = pd.Series(pd.to_numeric(d.nav, errors="coerce").values, index=pd.to_datetime(d.date, format="%d-%m-%Y")).sort_index()
    s = s[s > 0]
    return s.groupby(s.index.to_period("M")).last()


def rank() -> pd.DataFrame:
    n5 = pd.read_parquet(ROOT / "data" / "indices" / "NIFTY 500.parquet").close.astype(float)
    n5 = n5[~n5.index.duplicated()].sort_index()
    b = n5.groupby(n5.index.to_period("M")).last()
    b = b * np.exp(np.log(1.013) / 12 * np.arange(len(b)))            # + 1.3% dividends a year
    rows = []
    for f in OUT.glob("*.json"):
        j = json.loads(f.read_text(encoding="utf-8"))
        m = j.get("meta") or {}
        cat = m.get("scheme_category") or ""
        if not cat.startswith("Equity Scheme") or not j.get("data"):
            continue
        s = monthly(j)
        if s.index[0] > pd.Period("2013-12", "M") or s.index[-1] < b.index[-1] - 1:
            continue                                                  # too young, or no longer reported
        x = pd.concat([s, b], axis=1, keys=["f", "b"]).dropna()
        r3 = (x / x.shift(36)) ** (1 / 3) - 1
        w = r3[r3.index >= pd.Period("2016-01", "M")].dropna()
        if len(w) < 60:
            continue
        lead = (w.f - w.b) * 100
        y = x[x.index >= pd.Period("2015-12", "M")]
        yrs = (len(y) - 1) / 12
        rows.append({"code": m.get("scheme_code"), "fund": m.get("scheme_name"), "house": m.get("fund_house"),
                     "category": cat.replace("Equity Scheme - ", ""), "beat": (lead > 0).mean(), "lead": lead.median(),
                     "worst_lead": lead.min(), "cagr_2016": ((y.f.iloc[-1] / y.f.iloc[0]) ** (1 / yrs) - 1) * 100,
                     "bench_2016": ((y.b.iloc[-1] / y.b.iloc[0]) ** (1 / yrs) - 1) * 100,
                     "worst_fall": (y.f / y.f.cummax() - 1).min() * 100, "nav_to": str(s.index[-1])})
    R = pd.DataFrame(rows).sort_values(["beat", "lead"], ascending=False).reset_index(drop=True)
    R.to_csv(RANK, index=False)
    return R


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    c = candidates()
    print(f"{len(c)} direct-growth equity-looking schemes", flush=True)
    t0 = time.time()
    for k, x in enumerate(c, 1):
        fetch(x["schemeCode"])
        if k % 100 == 0:
            print(f"  {k}/{len(c)} ({time.time() - t0:.0f}s)", flush=True)
    R = rank()
    pd.set_option("display.width", 220, "display.max_colwidth", 60)
    print(f"{len(R)} equity funds with NAVs since 2013")
    print(R.head(25).round(2).to_string())


if __name__ == "__main__":
    main()
