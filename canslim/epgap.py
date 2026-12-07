"""Earnings gap-up list ("episodic pivot"): liquid stocks that gapped up on their quarterly results in the last 5 sessions.

Rules (as tested in canslim/experiments/early_signals.py and wider_stop.py, 2026-11-17):
  on the first session on/after the NSE-checked result date, or the session after it:
  open >= 3% above the previous close, close >= 7% above it, volume >= 3x the 50-day average.
Liquid universe as the scan (factors.universe_mask). Information only: it is not part of the CAN SLIM rules.
Tested: as its own 10-slot portfolio (8% stop, 25% trail from the peak) 24.6%/yr, Sharpe 1.01, worst drop -25.5% in
2016-22 and 28.5% / 1.20 / -29.1% in 2023-26 (CAN SLIM 25.6% / 1.34 / -21.1%). It was picked after a five-signal
tournament it did not pass outright, so this list builds a live record before any money follows it.
"""
import json

import numpy as np
import pandas as pd

LIST_NAME = "epgap"
DAYS = 5
GAP_OPEN, GAP_CLOSE, VOL_X = 1.03, 1.07, 3.0


def gap_list(P: dict, U: pd.DataFrame, rs_ibd: pd.DataFrame, fund: dict, on_list: set | None = None) -> pd.DataFrame:
    o, h, lo, c, v = P["open"], P["high"], P["low"], P["close"], P["volume"]
    idx = c.index
    tail = idx[-(DAYS + 260):]
    o, h, lo, c, v = (x.loc[tail] for x in (o, h, lo, c, v))
    v50 = v.rolling(50, min_periods=40).mean().shift(1)
    pc = c.shift(1)
    big = (o >= GAP_OPEN * pc) & (c >= GAP_CLOSE * pc) & (v >= VOL_X * v50)
    recent = c.index[-DAYS:]
    uni = U.loc[idx[-1]].reindex(c.columns).fillna(False).astype(bool)
    rs = rs_ibd.loc[idx[-1]].where(uni).rank(pct=True) * 99
    rng60 = h.shift(1).rolling(60, min_periods=50).max() / lo.shift(1).rolling(60, min_periods=50).min() - 1
    rows = []
    for sym in c.columns[uni.values]:
        f = fund.get(sym)
        if not f or "q" not in f:
            continue
        q = f["q"]
        kd = pd.to_datetime(q["known"]).dropna()
        kd = kd[kd >= recent[0] - pd.Timedelta(days=7)]
        for qd, known in kd.items():
            p0 = c.index.searchsorted(known)
            for p in (p0, p0 + 1):
                if p >= len(c.index) or c.index[p] not in recent or not bool(big.iat[p, c.columns.get_loc(sym)]):
                    continue
                j = c.columns.get_loc(sym)
                d = c.index[p]
                prev = q.loc[:qd]
                np_yoy = None
                if len(prev) >= 5 and prev["np"].iloc[-5] and prev["np"].iloc[-5] > 0:
                    np_yoy = (prev["np"].iloc[-1] / prev["np"].iloc[-5] - 1) * 100
                rows.append({
                    "symbol": sym, "gap date": f"{d:%Y-%m-%d}", "quarter": f"{pd.Timestamp(qd):%b %Y}",
                    "gap open %": round((o.iat[p, j] / pc.iat[p, j] - 1) * 100, 1),
                    "day %": round((c.iat[p, j] / pc.iat[p, j] - 1) * 100, 1),
                    "volume x": round(v.iat[p, j] / v50.iat[p, j], 1),
                    "profit yoy %": None if np_yoy is None else round(np_yoy, 0),
                    "quiet before": bool(rng60.iat[p, j] <= .35) if rng60.iat[p, j] == rng60.iat[p, j] else None,
                    "close": round(float(c.iat[-1, j]), 2),
                    "since gap %": round((c.iat[-1, j] / c.iat[p, j] - 1) * 100, 1),
                    "holds gap-day low": bool(c.iloc[p:, j].min() >= lo.iat[p, j]),
                    "RS": None if rs[sym] != rs[sym] else round(float(rs[sym]), 0),
                    "on CAN SLIM list": bool(on_list and sym in on_list),
                    "industry": f.get("industry"),
                })
                break
    if not rows:
        return pd.DataFrame()
    out = pd.DataFrame(rows).sort_values(["on CAN SLIM list", "gap date", "RS"], ascending=[True, False, False])
    out.insert(0, "rank", range(1, len(out) + 1))
    return out.reset_index(drop=True)


def store(c, d, df: pd.DataFrame):
    from canslim import db
    if df is None or not len(df):
        db.store_list(c, d, LIST_NAME, None)
        return
    extra = df.drop(columns=["rank", "symbol", "close"])
    conv = lambda v: None if v is None or (isinstance(v, float) and v != v) else (
        bool(v) if isinstance(v, (bool, np.bool_)) else float(v) if isinstance(v, (int, float, np.number)) else v)
    note = [json.dumps({k: conv(v) for k, v in r.items()}) for _, r in extra.iterrows()]
    db.store_list(c, d, LIST_NAME, df[["rank", "symbol", "close"]].assign(rs=df["RS"], note=note))
