"""Tender buybacks as a small shareholder. Plan: data/tune/better-system/PLAN5.md. usage: python buybacks.py PAGES_DIR"""
import sys, re, html, glob, os
import numpy as np, pandas as pd
CO = .003
def px(sym):
    f = f"data/prices/NSE_{sym}-EQ.parquet"
    if not os.path.exists(f): return None
    d = pd.read_parquet(f).astype(float); return d[~d.index.duplicated()]
def raw_close(sym, d):
    """NSE's own unadjusted close on a day, from the bhavcopy."""
    f = f"data/bhavcopy/{d.year}/{d:%Y%m%d}.csv.zip"
    if not os.path.exists(f): return np.nan
    b = pd.read_csv(f); b = b.rename(columns={"SYMBOL": "s", "SERIES": "r", "CLOSE": "c", "TckrSymb": "s", "SctySrs": "r", "ClsPric": "c"}); b = b[(b.s == sym) & (b.r == "EQ")]; return float(b.c.iloc[0]) if len(b) else np.nan
def page(f):
    t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<script.*?</script>|<style.*?</style>|<svg.*?</svg>|<[^>]+>", " ", open(f, encoding="utf-8").read(), flags=re.S)))
    num = lambda p: (lambda m: float(m.group(1).replace(",", "")) if m else np.nan)(re.search(p, t)); dt = lambda p: (lambda m: pd.to_datetime(m.group(1), format="%d %b %Y") if m else pd.NaT)(re.search(p + r" (\d{1,2} [A-Z][a-z]{2} \d{4})", t))
    s = re.search(r"NSE / BSE ([A-Z0-9&-]+) /", t)
    return dict(name=os.path.basename(f)[8:-5], sym=s.group(1) if s else None, ann=dt("Announced"), rec=dt("Record date"), close=dt("Tender closes"), pay=dt("Payment"), bp=num(r"Buyback price ₹([\d,.]+)"), rc=num(r"At the record-date close ₹([\d,.]+)"),
                size=num(r"Buyback size ₹([\d,.]+) Cr"), acc=num(r"Small shareholders ([\d.]+)% [\d,]+ shares tendered"), acc2=num(r"Accepted · small holders ([\d.]+)%"), site=num(r"Small shareholder outcome ([+-][\d.]+)%"))
def trade(r, wait=12, pay=False, entry="record"):
    p = px(r.sym) if r.sym else None
    if p is None or pd.isna(r.close) or pd.isna(r["rec"]): return None
    i = p.index.searchsorted(r["rec"]) - 1; c = p.index.searchsorted(r["rec"], side="right") - 1; e = p.index.searchsorted(r.close, side="right") - 1 + wait
    if pay: e = p.index.searchsorted(r.pay) if pd.notna(r.pay) else 10**9
    if i < 0 or e >= len(p) or (r["rec"] - p.index[i]).days > 7: return None
    rc = r.rc if r.rc > 0 else raw_close(r.sym, p.index[c])
    if not rc > 0: return None
    k = rc / p.close.iloc[c]; k = 1. if abs(k - 1) < .03 else k                           # our prices are split-adjusted, the buyback price is not
    if entry == "ann":
        i = p.index.searchsorted(r.ann, side="right") if pd.notna(r.ann) else 10**9
        if i >= c: return None
    b = (p.open.iloc[i] if entry == "ann" else p.close.iloc[i]) * k; s = p.open.iloc[e] * k; a = r.a / 100; raw_s = p.open.iloc[e] * k if not pay else p.close.iloc[e] * k
    n = N.reindex(N.index.union([p.index[i], p.index[e]])).ffill(); m = n[p.index[e]] / n[p.index[i]] - 1
    return dict(buy=b, prem=r.bp / b - 1, out=raw_s, d0=p.index[i], d1=p.index[e], k=k, days=(p.index[e] - p.index[i]).days, net=(a * r.bp + (1 - a) * raw_s * (1 - CO)) / (b * (1 + CO)) - 1, gross=(a * r.bp + (1 - a) * raw_s) / b - 1, plain=raw_s * (1 - CO) / (b * (1 + CO)) - 1, mkt=m, val=(p.close * p.volume).iloc[max(i - 20, 0):i].median() / 1e7)
def tv(x): return x.mean() / x.std(ddof=1) * len(x) ** .5 if len(x) > 2 else np.nan
def show(tag, T):
    x = T.net - T.mkt; b3 = x.sort_values()[:-3] if len(x) > 3 else x
    print(f"{tag:34s} n {len(T):3d}  mean net {T.net.mean():+6.2%}  median {T.net.median():+6.2%}  won {(T.net > 0).mean():4.0%}  worst {T.net.min():+6.1%} | over Nifty 500 {x.mean():+6.2%} (t {tv(x):4.1f}), without best 3 {b3.mean():+6.2%} | stock alone {(T.plain - T.mkt).mean():+6.2%} | days {T.days.mean():.0f}")
if __name__ == "__main__":
    ix = [f for f in ("data/prices/NSE_NIFTY500-INDEX.parquet", "data/prices/NSE_NIFTY50-INDEX.parquet") if os.path.exists(f)][0]; N = pd.read_parquet(ix).close.astype(float); N = N[~N.index.duplicated()]; print("index", ix, N.index[-1].date())
    d = pd.DataFrame([page(f) for f in sorted(glob.glob(sys.argv[1] + "/buyback_*.html"))]); d["a"] = d.acc.fillna(d.acc2); print(len(d), "buybacks; missing:", d.isna().sum().to_dict()); print("no symbol:", d[d.sym.isna()].name.tolist()); d = d[d.a.notna()].reset_index(drop=True)
    q = d.join(pd.DataFrame([trade(r, pay=True) or {} for _, r in d.iterrows()])).dropna(subset=["net", "site"]); z = q.gross * 100 - q.site; print(f"check against the site's own outcomes, exit on the payment day: {len(q)} trades, within 0.3 points {(z.abs() < .3).sum()}, off: {[(n, round(v, 1)) for n, v in zip(q.name, z) if abs(v) >= .3]}")
    T = d.join(pd.DataFrame([trade(r) or {} for _, r in d.iterrows()])); print("not traded (no prices, or exit still ahead):", T[T.net.isna()].name.tolist()); T = T.dropna(subset=["net"]).sort_values("rec"); T.to_parquet(sys.argv[1] + "/trades.parquet")
    print(T[["sym", "rec", "size", "a", "bp", "buy", "k", "prem", "net", "mkt", "plain", "val"]].to_string(index=False, float_format="%.3f")); print()
    R = {"T1 every tender buyback": T, "T2 premium 10%+": T[T.prem >= .10], "T3 premium 10%+, Rs 100 cr+": T[(T.prem >= .10) & (T["size"] >= 100)]}
    for t, x in R.items(): show(t, x)
    for t, x in R.items(): show("  from Apr 2026 (gains tax only)", x[x["rec"] >= "2026-04-01"]); show("  before Apr 2026", x[x["rec"] < "2026-04-01"])
