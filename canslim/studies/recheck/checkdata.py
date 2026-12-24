"""Checks every price series before a test may use it: missing days, holes, repeated days, one-day errors that reverse the next day.
A test calls need(...); it stops the run if anything is wrong. usage: python checkdata.py LIVE.pkl MKTDIR   (prints the full report)"""
import sys

import numpy as np
import pandas as pd

A, B = pd.Timestamp("2016-01-01"), pd.Timestamp("2026-12-23")


def problems(s: pd.Series, days=None, hole=5, spike=.02, zero_run=5, other=None) -> list:
    """days: the days that must be there (else no gap longer than `hole` calendar days). spike: a move this big that is undone the next day by the same amount.
    other: a second source (or several); a move one of them shows too (within 1 point) is a real one."""
    s, out = s.sort_index(), []
    if s.index.duplicated().any():
        out.append(f"{int(s.index.duplicated().sum())} repeated days")
    s = s[~s.index.duplicated()].dropna()
    w = s[(s.index >= A) & (s.index <= B)]
    if len(w) == 0:
        return ["no data"]
    if days is not None:
        need_ = days[(days >= A) & (days <= B)]
        miss = need_.difference(w.index)
        if len(miss):
            out.append(f"{len(miss)} trading days missing: " + ", ".join(str(d.date()) for d in miss[:10]) + (" ..." if len(miss) > 10 else ""))
    else:
        g = w.index.to_series().diff().dt.days
        out += [f"hole of {int(v)} days before {d.date()}" for d, v in g[g > hole].items()]
        if (w.index[0] - A).days > hole or (B - w.index[-1]).days > hole:
            out.append(f"covers only {w.index[0].date()} to {w.index[-1].date()}")
    r = w.pct_change()
    back = r.shift(-1)
    bad = w.index[((r.abs() > spike) & ((1 + r) * (1 + back) - 1).abs().lt(r.abs() * .1)).values]
    if other is not None and len(bad):
        for o in other if isinstance(other, list) else [other]:
            o = o.dropna().sort_index()
            o = o[~o.index.duplicated()].reindex(w.index.union(o.index)).ffill().reindex(w.index).pct_change()
            bad = [d for d in bad if not abs(o[d] - r[d]) < .01]
    if len(bad):
        out.append("one-day errors: " + ", ".join(f"{d.date()} {r[d]:+.1%}" for d in bad[:8]))
    same = (r == 0).astype(int)
    run = same.groupby((same == 0).cumsum()).sum().max()
    if run >= zero_run:
        out.append(f"same price {int(run) + 1} days in a row")
    if (w <= 0).any():
        out.append("zero or negative prices")
    return out


def need(**series):
    """need(name=(series, days or None, options)): stop unless every series is clean."""
    bad = {n: p for n, (s, d, o) in series.items() if (p := problems(s, d, **o))}
    if bad:
        raise SystemExit("DATA NOT CLEAN, test not run:\n" + "\n".join(f"  {n}: {'; '.join(p)}" for n, p in bad.items()))


if __name__ == "__main__":
    import json
    import urllib.request
    from trade import load
    D, M = load(sys.argv[1]), sys.argv[2]
    days = D["days"]
    f = lambda p: (lambda x: x.set_axis(pd.to_datetime(x.index)))(pd.read_parquet(p).close.astype(float))
    m = lambda n: pd.read_parquet(f"{M}/{n}.parquet").close
    n5 = pd.Series(D["n5"], days)
    raw = f("data/indices/NIFTY 500.parquet").combine_first(f("data/prices/NSE_NIFTY500-INDEX.parquet"))
    S = {"Nifty 500 as used in the tests": (raw, days, {}), "Nifty 500, niftyindices only": (f("data/indices/NIFTY 500.parquet"), days, {}), "Nifty 500, the app's file (Fyers)": (f("data/prices/NSE_NIFTY500-INDEX.parquet"), days, {}),
         "Nifty 50, the app's file (Fyers)": (f("data/prices/NSE_NIFTY50-INDEX.parquet"), days, {}), "gold (GOLDBEES, NSE)": (pd.Series(np.where(D["traded"][:, D["syms"].index("GOLDBEES")], D["gold"][:, 1], np.nan), days), days, {}),
         "Bitcoin (Yahoo)": (m("BTC-USD"), None, dict(hole=1, spike=.15)), "rupee per dollar": (m("INRX"), None, {}), "Nasdaq 100 fund QQQ": (m("QQQ"), None, dict(spike=.05)), "Nifty 50, Yahoo (hedge test)": (m("NSEI"), days, {}),
         "overnight rate, raw file": (f("data/indices/NIFTY 1D RATE INDEX.parquet"), days, dict(spike=.005)), "10-year bonds, raw file": (f("data/indices/NIFTY 10 YR BENCHMARK G-SEC.parquet"), days, dict(spike=.015))}
    for n, (s, d, o) in S.items():
        p = problems(s, d, **o)
        print(("OK   " if not p else "BAD  ") + n + ("" if not p else ": " + "; ".join(p)))
    print("index in the test equals that file on every day:", bool(np.allclose(n5.reindex(days[days >= A]), raw.reindex(days[days >= A]))))
    k = pd.Series(D["traded"].sum(1), days)[A:B]
    thin = k[k < .8 * k.rolling(21, center=True, min_periods=5).median()]
    print("NSE stock files:", len(k), "trading days, days with far fewer stocks than usual:", {str(d.date()): int(v) for d, v in thin.items()} or "none")
    e = pd.bdate_range(A, B).difference(days)
    print("weekdays without an NSE file:", len(e), "in 11 years (about 14 holidays a year expected) | longest stretch", int(pd.Series(days[days >= A]).diff().dt.days.max()), "days")
    try:                                                                                  # Bitcoin against a second exchange
        rows, t = [], 1502928000000
        while True:
            u = f"https://api.binance.com/api/v3/klines?symbol=BTCUSDT&interval=1d&limit=1000&startTime={t}"
            x = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20))
            rows += x
            if len(x) < 1000:
                break
            t = x[-1][0] + 86400000
        b = pd.Series([float(r[4]) for r in rows], pd.to_datetime([r[0] for r in rows], unit="ms"))
        j = pd.concat([m("BTC-USD"), b], axis=1, keys=["y", "b"]).dropna().iloc[:-1]
        q = (j.y / j.b - 1).abs()
        print(f"Bitcoin, Yahoo against Binance: {len(j)} days from {j.index[0].date()}, off by more than 2% on {int((q > .02).sum())}, more than 5% on {int((q > .05).sum())}")
    except Exception as ex:
        print("Bitcoin second source not reachable:", type(ex).__name__)
    w = pd.concat([S["gold (GOLDBEES, NSE)"][0], (m("GCF") * m("INRX")).dropna()], axis=1).sort_index().ffill().dropna()[A:B].resample("ME").last().pct_change().dropna()
    print(f"gold, NSE fund against world price in rupees: monthly moves agree {w.iloc[:, 0].corr(w.iloc[:, 1]):.2f}")
