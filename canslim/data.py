"""Research data layer: corporate-action-adjusted price panels + point-in-time fundamentals.

Fyers daily bars are NOT adjusted for bonuses/splits/demergers. NSE price bands
(2-20%) make a genuine overnight gap of -25% or worse almost impossible, so such
a gap is treated as a corporate action and all earlier bars are scaled by
open/prev_close (snapped to a clean ratio like 1/2, 1/5, 2/3 when within 2%).
"""
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

from canslim import resultdates

ROOT = Path(__file__).resolve().parent.parent
PRICES = ROOT / "data" / "prices"
FUND = ROOT / "data" / "fundamentals"
CACHE = ROOT / "data" / "cache"
GAP = -0.25
CLEAN = [1 / 2, 1 / 3, 2 / 3, 1 / 4, 3 / 4, 1 / 5, 2 / 5, 1 / 10, 1 / 20, 3 / 5, 4 / 5, 1 / 1.5]


def adjust(df: pd.DataFrame) -> pd.DataFrame:
    df = df.astype(float)
    gap = df["open"] / df["close"].shift() - 1
    for d in gap[gap <= GAP].index[::-1]:
        f = df.at[d, "open"] / df["close"].shift().at[d]
        near = min(CLEAN, key=lambda r: abs(r - f))
        f = near if abs(near - f) / f < 0.02 else f
        before = df.index < d
        df.loc[before, ["open", "high", "low", "close"]] *= f
        df.loc[before, "volume"] /= f
    return df


def name_of(f: Path) -> str:
    return f.stem[4:-3]          # NSE_ABC-EQ -> ABC  ('&' stored as 'and')


def panels(refresh: bool = False) -> dict:
    """Wide DataFrames (date x symbol): open, high, low, close, volume. Cached."""
    CACHE.mkdir(parents=True, exist_ok=True)
    keys = ["open", "high", "low", "close", "volume"]
    cp = {k: CACHE / f"panel_{k}.parquet" for k in keys}
    newest = max((f.stat().st_mtime for f in PRICES.glob("*.parquet")), default=0)
    if not refresh and all(p.exists() and p.stat().st_mtime > newest for p in cp.values()):
        return {k: pd.read_parquet(p) for k, p in cp.items()}
    cols = {k: {} for k in keys}
    from canslim.prices import bse_only, _file
    files = [(f, name_of(f)) for f in PRICES.glob("NSE_*-EQ.parquet")]
    # companies listed only on BSE (prices.bse_only, added 2026-12-21): BSE_<code>-<group>.parquet under their own symbol
    files += [(_file(r.fyers), r.symbol) for r in bse_only().itertuples() if _file(r.fyers).exists()]
    for f, name in files:
        df = pd.read_parquet(f)
        if len(df) < 60:
            continue
        df = adjust(df[~df.index.duplicated()])
        for k in keys:
            cols[k][name] = df[k]
    out = {k: pd.DataFrame(v).sort_index() for k, v in cols.items()}
    idx = out["close"].index
    out = {k: v.reindex(idx) for k, v in out.items()}
    for k, v in out.items():
        v.to_parquet(cp[k])
    return out


def index_close(name: str = "NIFTY500") -> pd.Series:
    return pd.read_parquet(PRICES / f"NSE_{name}-INDEX.parquet")["close"]


# ------------------------------------------------------------- fundamentals
def _dated(values) -> pd.Series:
    s = pd.Series({pd.Timestamp(d): v for d, v in (values or []) if v is not None}, dtype=float)
    s.index = pd.DatetimeIndex(s.index)
    return s[~s.index.duplicated()].sort_index()


def _table_quarters(t: dict) -> pd.DataFrame:
    """sales / npm by quarter end from the page's quarterly results table ('Sep 2026' or 'Sep 2026  (S)' columns;
    banks and NBFCs show 'Revenue' instead of 'Sales')."""
    sales_row = t.get("Sales") or t.get("Revenue") or {}
    np_row = t.get("Net Profit") or {}
    rows = {}
    for k, v in sales_row.items():
        try:
            qe = pd.Timestamp(re.sub(r"\s*\(.*?\)\s*$", "", k)) + pd.offsets.MonthEnd(0)
        except Exception:
            continue
        n = np_row.get(k)
        if v is not None and n is not None and v != 0:
            rows[qe] = {"sales": float(v), "npm": float(n) / float(v) * 100}
    return pd.DataFrame.from_dict(rows, orient="index", columns=["sales", "npm"]).sort_index()


def _fill_gaps(q: pd.DataFrame, d: dict) -> pd.DataFrame:
    """Fill quarters missing from the Screener basis (usually consolidated) from (1) Screener's standalone
    history and (2) NSE's own result filings (canslim.fillgaps). Only missing quarters are filled; the
    source of each quarter is kept in q.src. Added 2026-12-21 (CUPID had no consolidated Mar 2022-Sep 2023)."""
    q = q[q.sales.notna()]          # blank rows are re-created by the caller's calendar reindex
    hs = d.get("history_s") or {}
    if hs:
        st = pd.DataFrame({"sales": _dated(hs.get("Quarter Sales")), "npm": _dated(hs.get("NPM"))}).dropna()
        st = st[~st.index.isin(q.index)]
        if len(st):
            q = pd.concat([q, st.assign(src="screener_standalone")]).sort_index()
    nq = d.get("nse_q") or {}
    rows = {pd.Timestamp(k): v for k, v in nq.items() if pd.Timestamp(k) not in q.index and v.get("sales")}
    if rows:
        x = pd.DataFrame({k: {"sales": v["sales"], "npm": v["np"] / v["sales"] * 100, "src": "nse_filing"}
                          for k, v in rows.items()}).T
        x[["sales", "npm"]] = x[["sales", "npm"]].astype(float)
        q = pd.concat([q, x]).sort_index()
    # (3) one quarter of a financial year still missing: the year's total minus the other three quarters
    # (all three from the same Screener basis as the yearly figure). NSE Ltd had no Dec 2025 quarter.
    ann = d.get("annual") or {}
    def yearly(*keys):
        out = {}
        for key in keys:
            for k, v in (ann.get(key) or {}).items():
                try:
                    out[pd.Timestamp(re.sub(r"\s*\(.*?\)\s*$", "", k)) + pd.offsets.MonthEnd(0)] = v
                except Exception:
                    pass
            if out:
                break
        return out
    a_s, a_n = yearly("Sales", "Revenue"), yearly("Net Profit")
    if len(q) and set(q.index.month) <= {3, 6, 9, 12}:
        add = {}
        for fy, sv in a_s.items():
            nv = a_n.get(fy)
            if sv is None or nv is None or fy.month not in (3, 6, 9, 12):
                continue
            qs = pd.date_range(fy - pd.offsets.QuarterEnd(3), fy, freq="QE")
            have = q.reindex(qs)
            if have.sales.isna().sum() != 1 or not have.src.dropna().eq("screener").all():
                continue
            m = have.index[have.sales.isna()][0]
            if m < q.index.min() or m > q.index.max():
                continue
            # prefer the page's results table (its Net Profit is the one the yearly total adds up from)
            tbl = _table_quarters(d.get("quarters") or {}).reindex(qs)
            use = tbl if tbl.sales.notna().sum() == 3 and tbl.sales.isna().equals(have.sales.isna()) else have
            npq = use.sales * use.npm / 100
            ms, mn = sv - use.sales.sum(), nv - npq.sum()
            if ms > 0 and abs(ms) < 0.6 * sv:
                add[m] = {"sales": ms, "npm": mn / ms * 100, "src": "annual_residual", "fy_end": fy}
        if add:
            q = pd.concat([q, pd.DataFrame(add).T.astype({"sales": float, "npm": float})]).sort_index()
            q["fy_end"] = pd.to_datetime(q["fy_end"])
    return q


def _spans(sales: pd.Series) -> pd.Series:
    """Months each row covers: 6 for half-yearly results (SME companies report Mar and Sep only),
    else 3. A row is half-yearly when it ends in Mar/Sep, the quarter before it is missing and the
    one before that is present, in a run of at least two such rows (a lone missing quarter is a hole,
    not a half-year). The first row of a run's company history counts too."""
    real = sales.notna().values
    n = len(sales)
    cand = [real[i] and sales.index[i].month in (3, 9) and i >= 2 and not real[i - 1] and real[i - 2]
            for i in range(n)]
    half = [False] * n
    for i in range(n):
        if cand[i] and ((i + 2 < n and cand[i + 2]) or (i >= 2 and cand[i - 2])):
            half[i] = True
    for i in range(n):          # the row that opens a run (its own previous half is before our data)
        if real[i] and not half[i] and i + 2 < n and half[i + 2] and sales.index[i].month in (3, 9) \
                and (i == 0 or not real[i - 1]) and not real[i + 1]:
            half[i] = True
    return pd.Series(np.where(half, 6, 3), index=sales.index)


def fundamentals() -> dict:
    """Per symbol, point-in-time quarterly table:
        quarter end, sales, net profit (= sales * NPM), announce date (when it became known)
    plus annual net profit / equity for ROE and the Screener industry path."""
    out = {}
    for f in FUND.glob("*.json"):
        if f.name.startswith("_"):
            continue
        d = json.loads(f.read_text())
        h = d.get("history") or {}
        sales, npm, eps = _dated(h.get("Quarter Sales")), _dated(h.get("NPM")), _dated(h.get("EPS"))
        q = pd.DataFrame({"sales": sales, "npm": npm}).dropna()
        # The chart history stops early for some companies (2026-12-07: TATAELXSI ended 2015, RAILTEL 2023, while
        # the page's results table had Sep 2026). Continue it with the table's quarters that come after it.
        tq = _table_quarters(d.get("quarters") or {})
        if len(tq):
            tq = tq[tq.index > (q.index.max() if len(q) else pd.Timestamp("1900-01-01"))]
            q = pd.concat([q, tq]).sort_index() if len(tq) else q
        q["src"] = "screener"
        q = _fill_gaps(q, d)
        if q.empty:
            continue
        # blank quarters for any gap, so that shift(4) in factors always means "the same quarter a year earlier"
        # (before 2026-12-21 only done when the page table extended the history)
        if set(q.index.month) <= {3, 6, 9, 12}:
            q = q.reindex(pd.date_range(q.index.min(), q.index.max(), freq="QE"))
        q["span"] = _spans(q.sales)
        q["np"] = q.sales * q.npm / 100
        # announce date = first TTM-EPS stamp after the quarter end (within 120 days);
        # fallback to the SEBI deadline (45 days; 60 for the March quarter)
        ann = []
        for qe in q.index:
            later = eps.index[(eps.index > qe) & (eps.index <= qe + pd.Timedelta(days=120))]
            ann.append(later[0] if len(later) else qe + pd.Timedelta(days=60 if qe.month == 3 else 45))
        q["known_screener"] = pd.DatetimeIndex(ann)
        # NSE-checked (2026-11-15 audit): never earlier than NSE's own result filing for that quarter
        ck = resultdates.checked(f.stem, q.index, q["known_screener"])
        q["known"], q["known_src"] = ck["known"].values, ck["src"].values
        # a quarter worked out from the yearly total is known only when the year's last quarter is
        if "fy_end" in q:
            for m in q.index[q.src.eq("annual_residual")]:
                fy = q.at[m, "fy_end"]
                if fy in q.index and pd.notna(q.at[fy, "known"]):
                    q.loc[m, "known"] = max(q.at[m, "known"], q.at[fy, "known"])
            q = q.drop(columns="fy_end")
        a, b = d["annual"], d["balance"]

        def row(tbl, key):
            s = {}
            for k, v in (tbl.get(key) or {}).items():
                try:                        # Screener marks some columns "Dec 2025  (S)" (standalone) since 2026-11-28
                    s[pd.Timestamp(re.sub(r"\s*\(.*?\)\s*$", "", k)) + pd.offsets.MonthEnd(0)] = v
                except Exception:
                    pass
            r = pd.Series(s, dtype=float).dropna().sort_index()
            r.index = pd.DatetimeIndex(r.index)
            return r
        eq = row(b, "Equity Capital").add(row(b, "Reserves"), fill_value=0)
        sh = d.get("shareholding", {})
        inst = row(sh, "FIIs").add(row(sh, "DIIs"), fill_value=0)
        ind = d.get("industry") or []
        out[f.stem] = {"q": q, "a_np": row(a, "Net Profit"), "equity": eq, "inst": inst,
                       "sector": ind[0] if ind else None, "industry": ind[-1] if ind else None,
                       "debt": row(b, "Borrowings")}
    return out
