"""The systems rebuilt from raw files with own code (PLAN11.md, V1). Imports nothing from canslim; shares no price source with the app.
usage: python rebuild.py PXDIR OUT.pkl [OUT_WITH_DEAD.pkl]      PXDIR from nse.py."""
import glob
import json
import os
import pickle
import re
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

ME, DAY = pd.offsets.MonthEnd, pd.Timedelta(days=1)


# ---------------------------------------------------------------- prices
def actions():
    """{(symbol, ex-date): price factor} from NSE's corporate actions: bonus a:b -> b / (a + b), split from X to Y -> Y / X."""
    out = {}
    for f in glob.glob("data/events/ca/*.json"):
        for r in json.load(open(f)):
            t, k = r.get("subject") or "", 1.0
            for a, b in re.findall(r"bonus[^0-9]{0,25}(\d+)\s*:\s*(\d+)", t, re.I):
                k *= int(b) / (int(a) + int(b))
            m = re.search(r"from\s*r[se]\.?\s*([\d.]+).*?to\s*r[se]\.?\s*([\d.]+)", t, re.I) if re.search("split|sub-?division", t, re.I) else None
            if m:
                k *= float(m[2].strip(".")) / float(m[1].strip("."))
            if 0 < k < .97:
                try:
                    out[(r["symbol"].replace("&", "and"), pd.to_datetime(r["exDate"], format="%d-%b-%Y"))] = k
                except Exception:
                    pass
    return out


def prices(d, first=2014, last=2100):
    x = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(d + "/y*.parquet")) if first <= int(os.path.basename(f)[1:5]) <= last], ignore_index=True)
    x = x[(x.close > 0) & (x.open > 0)]
    x = x.sort_values(["sym", "date", "volume"]).drop_duplicates(["sym", "date"], keep="last")
    # renamed stocks: a symbol that ends and another that starts within 15 days with the same ISIN are one stock, under the newest name
    life = x.groupby("sym").date.agg(["min", "max"])
    last_isin = x.dropna(subset=["isin"]).groupby("sym").isin.last()
    first_isin = x.dropna(subset=["isin"]).groupby("sym").isin.first()
    start = defaultdict(list)
    for s, i in first_isin.items():
        start[i].append(s)
    to = {}
    for s, i in last_isin.items():
        n = [t for t in start.get(i, []) if t != s and life["min"][t] > life["max"][s] and (life["min"][t] - life["max"][s]).days <= 15]
        if n:
            to[s] = n[0]

    def newest(s):
        while s in to:
            s = to[s]
        return s
    x["old"] = x.sym
    x["sym"] = x.sym.map({s: newest(s) for s in life.index})
    x = x.sort_values(["sym", "date"]).drop_duplicates(["sym", "date"], keep="last").reset_index(drop=True)
    same = x.sym.eq(x.sym.shift())
    pc = x.close.shift().where(same)
    # splits and bonuses: NSE's own list of corporate actions first; else a fall at the open that no price band allows (demergers)
    act = actions()
    f = pd.Series([act.get(z, np.nan) for z in zip(x.old, x.date)], index=x.index).where(same)
    gap = x.open / pc
    listed = f.notna() & ((gap / f).between(.7, 1.4))
    f = f.where(listed)
    f = f.where(f.notna() | ~((gap <= .75) & same), gap).fillna(1.0)
    merged = same & (x.prev / pc > 1.6) & (gap / (x.prev / pc)).between(.7, 1.4)     # shares consolidated (10 old = 1 new): NSE restates the previous close
    f = f.where(~merged, x.prev / pc)
    x["k"] = f
    x["k"] = x[::-1].groupby("sym").k.cumprod()[::-1] / x.k         # product of the later factors only
    info = {"renamed": len(to), "consolidated": int(merged.sum()), "on NSE's list": int(listed.sum()), "found by gap": int((f.ne(1) & ~listed).sum())}
    W = {c: x.assign(v=x[c] * x.k).pivot(index="date", columns="sym", values="v") for c in ("open", "high", "low", "close")}
    W["value"] = x.pivot(index="date", columns="sym", values="value")
    W["volume"] = x.assign(v=x.volume / x.k).pivot(index="date", columns="sym", values="v")
    W["raw"] = x.pivot(index="date", columns="sym", values="close")
    W["names"] = dict(zip(x.old, x.sym))
    return W, info


# ---------------------------------------------------------------- market state: distribution days, rally attempt, follow-through
def market(close, vol):
    c, v, n = close.values, vol.values, len(close)
    r = np.r_[np.nan, c[1:] / c[:-1] - 1] * 100
    s = pd.Series(c)
    m50, m200, hi, lo50 = s.rolling(50).mean().values, s.rolling(200).mean().values, s.rolling(252, min_periods=200).max().values, s.rolling(50, min_periods=20).min().values
    bad = np.r_[False, (r[1:] <= -.2) & (v[1:] > v[:-1])]
    up, out, day, low, floor, peak, since = 0, np.zeros(n, bool), 0, None, None, None, -1
    for i in range(n):
        a = max(0, i - 24, since + 1)
        cnt = sum(bad[j] and c[i] < c[j] * 1.05 for j in range(a, i + 1))
        strong = i >= 10 and c[i] > m50[i] > m200[i] and m50[i] > m50[i - 10] and c[i] >= .95 * hi[i]
        if up:
            peak = max(peak, c[i])
            if c[i] < floor or cnt >= 6 or (c[i] < m50[i] and cnt >= 4) or c[i] <= peak * .92:
                up, day, low = 0, 0, c[i]
        elif strong:
            up, day, floor, peak, since = 1, 0, lo50[i], c[i], i
        elif day == 0:
            low = c[i] if low is None else min(low, c[i])
            if i and r[i] > 0 and c[i - 1] <= low * 1.03:
                day = 1
        elif c[i] < low:
            day, low = 0, c[i]
        else:
            day += 1
            if 4 <= day <= 20 and r[i] >= 1.2 and v[i] > v[i - 1]:
                up, day, floor, peak, since = 1, 0, low, c[i], i
        out[i] = bool(up)
    return pd.Series(out, index=close.index)


# ---------------------------------------------------------------- earnings
def qend(k):
    try:
        return pd.Timestamp(re.sub(r"\s*\(.*?\)", "", k).strip()) + ME(0)
    except Exception:
        return None


def line(t, *names):
    for n in names:
        r = {qend(k): v for k, v in (t.get(n) or {}).items() if v is not None and qend(k) is not None}
        if r:
            return r
    return {}


def earnings(path, filed):
    J = json.load(open(path))
    H = lambda h, k: {pd.Timestamp(a): b for a, b in ((h or {}).get(k) or []) if b is not None}
    h, hs = J.get("history"), J.get("history_s")
    S, M, E = H(h, "Quarter Sales"), H(h, "NPM"), sorted(H(h, "EPS"))
    Q = {q: (S[q], S[q] * M[q] / 100) for q in S if q in M}
    ts, tn = line(J.get("quarters") or {}, "Sales", "Revenue"), line(J.get("quarters") or {}, "Net Profit")
    end = max(Q) if Q else pd.Timestamp("1900-01-01")
    Q.update({q: (v, tn[q]) for q, v in ts.items() if q > end and v and q in tn})
    S, M = H(hs, "Quarter Sales"), H(hs, "NPM")
    for q in S:
        if q in M:
            Q.setdefault(q, (S[q], S[q] * M[q] / 100))
    for q, v in (J.get("nse_q") or {}).items():
        if v.get("sales"):
            Q.setdefault(pd.Timestamp(q), (v["sales"], v["np"]))
    qs = sorted(Q)
    back = lambda q, n: q - ME(3 * n)
    # when each quarter became public: never before the exchange got it; filed before 09:15 counts for the day before
    known, lags, weak = {}, [], []
    for q in qs:
        st = next((e for e in E if q < e <= q + 120 * DAY), None) or q + (60 if q.month == 3 else 45) * DAY
        hi, t = min(q + 150 * DAY, q + ME(3) + DAY), None
        for kind in ("result", "bse", "board"):
            for z in filed.get(kind, ()):
                if q + DAY < z < hi and (kind != "board" or any(z <= y <= z + 5 * DAY for y in filed.get("confirm", ()))):
                    t = z
                    break
            if t is not None:
                break
        if t is not None:
            e = (t - pd.Timedelta(hours=9, minutes=15)).normalize()
            known[q] = max(st, e)
            lags.append((e - q).days)
        else:
            known[q] = st
            if (st - q).days < 21:
                weak.append(q)
    for q in weak:
        known[q] = max(known[q], q + (int(np.median(lags)) if len(lags) >= 4 else 60 if q.month == 3 else 45) * DAY)
    an, bal = line(J["annual"], "Net Profit"), J["balance"]
    a = pd.Series(an, dtype=float).sort_index()
    ev, run = [], 0
    P = {q: Q[q][1] for q in qs}
    for q in qs:
        p = back(q, 4)
        g = None if p not in P else (P[q] / P[p] - 1) * 100 if P[p] > 0 else 100.0 if P[q] > 0 else None
        run = run + 1 if g is not None and g >= 20 else 0
        sg = (Q[q][0] / Q[p][0] - 1) * 100 if p in Q and Q[p][0] > 0 else None
        year = lambda z: sum(P[back(z, i)] for i in range(4)) if all(back(z, i) in P for i in range(4)) else None
        now, then = year(q), year(back(q, 12))
        if then is None and len(a) > 1 and a.index[0] <= back(q, 12) <= a.index[-1]:
            b = back(q, 12)
            then = float(np.interp(b.as_unit("ns").value, a.index.as_unit("ns").asi8, a.values))      # both in ns: mixed units gave wrong growth in the first run
        cagr = ((now / then) ** (1 / 3) - 1) * 100 if now and then and now > 0 and then > 0 else None
        mu = p in Q and Q[p][0] and Q[q][0] and Q[q][1] / Q[q][0] > Q[p][1] / Q[p][0]
        ev.append((known[q], g is not None, g is not None and g >= 25, (sg is not None and sg >= 20) or run >= 2, cagr is not None and cagr >= 15, bool(mu)))
    eq, rs = line(bal, "Equity Capital"), line(bal, "Reserves")
    roe = {k + 60 * DAY: an[k] / (eq.get(k, 0) + rs.get(k, 0)) >= .20 for k in an if (k in eq or k in rs) and eq.get(k, 0) + rs.get(k, 0)}
    return ev, roe, (J.get("industry") or [None])[-1], sorted(known.values())


def one(a):
    s, filed = a
    return s, earnings(f"data/fundamentals/{s}.json", filed)


def main(d, out, out_dead=None):
    """out_dead: also save a version whose gap-ups include stocks without earnings figures (mostly delisted)."""
    F = pd.read_parquet("data/events/result_filings.parquet")
    filed = {s: {k: [pd.Timestamp(t) for t in np.sort(z.ts.values)] for k, z in g.groupby("kind")} for s, g in F.groupby("sym")}
    pool = ProcessPoolExecutor(5)
    have = [os.path.basename(p)[:-5] for p in glob.glob("data/fundamentals/*.json") if not os.path.basename(p).startswith("_")]
    jobs = pool.map(one, [(s, filed.get(s, {})) for s in have], chunksize=40)
    W, info = prices(d)
    for s in filter(None, os.environ.get("APP_PRICES", "").split(",")):       # put the app's (faulty) prices back for these stocks, to see what they did
        for k in ("open", "high", "low", "close", "volume"):
            W[k][s] = pd.read_parquet(f"data/cache/panel_{k}.parquet", columns=[s])[s].reindex(W[k].index)
    C, days = W["close"], W["close"].index
    print("stocks", C.shape[1], "days", len(days), days[0].date(), days[-1].date(), info, flush=True)
    ind, res, flags = {}, {}, {k: np.zeros(C.shape, bool) for k in ("has", "profit", "sales", "cagr", "margin", "roe")}
    col = {s: j for j, s in enumerate(C.columns)}
    for s, (ev, roe, group, seen) in jobs:
        if s not in col:
            continue
        j, ind[s], res[s] = col[s], group, seen
        if len(ev) >= 6:
            at = days.searchsorted([e[0] for e in ev])
            for i, e in sorted(zip(at, ev), key=lambda z: (z[0], z[1][0])):
                for k, v in zip(("has", "profit", "sales", "cagr", "margin"), e[1:]):
                    flags[k][i:, j] = v
        for t in sorted(roe):
            flags["roe"][days.searchsorted(t):, j] = roe[t]
    print("companies with earnings", len(ind), flush=True)
    # ---- price rules
    m = {n: C.rolling(n, min_periods=int(n * .9)).mean() for n in (50, 150, 200)}
    trend = (C > m[50]) & (m[50] > m[150]) & (m[150] > m[200]) & (m[200] > m[200].shift(21))
    high = C >= .85 * W["high"].rolling(252, min_periods=200).max()
    q = lambda a, b: C.shift(a) / C.shift(b) - 1
    rs = .4 * q(0, 63) + .2 * q(63, 126) + .2 * q(126, 189) + .2 * q(189, 252)
    liq = (C >= 20) & ((C * W["volume"]).rolling(50, min_periods=40).median() >= 3e7) & (C.notna().rolling(252, min_periods=1).sum() >= 200)
    rank = rs.where(liq & flags["has"]).rank(axis=1, pct=True)
    ok = liq & trend & high & (rank >= .8)
    for k in flags:
        ok &= flags[k]
    if os.environ.get("PARTS"):                                      # pieces for other liquidity limits (less_traded.py)
        good = np.logical_and.reduce([flags[k] for k in flags])
        np.savez(os.environ["PARTS"], good=good, has=flags["has"], price=(trend & high).values, rs=rs.values.astype("float32"), med=(C * W["volume"]).rolling(50, min_periods=40).median().values.astype("float32"),
                 base=((C >= 20) & (C.notna().rolling(252, min_periods=1).sum() >= 200)).values, H=W["high"].values.astype("float32"), L=W["low"].values.astype("float32"))
    # ---- market: Nifty 500 from niftyindices.com, volume = money traded in all NSE stocks
    n5 = pd.read_parquet("data/indices/NIFTY 500.parquet").close.astype(float).sort_index()
    n5 = n5[~n5.index.duplicated()]
    f = pd.read_parquet("data/prices/NSE_NIFTY500-INDEX.parquet").close.astype(float)      # only for days the first file lacks
    n5 = n5.combine_first(f).reindex(days).dropna()                                        # also special sessions it lacks (2026-02-01)
    mk = market(n5, W["value"].sum(axis=1).reindex(n5.index)).reindex(days).ffill().fillna(False).astype(bool)
    # ---- gap-ups on results
    pc, vx = C.shift(1), W["volume"] / W["volume"].rolling(50, min_periods=40).mean().shift(1)
    J = ((W["open"] >= 1.03 * pc) & (C >= 1.07 * pc) & (vx >= 3)).values
    L, R = liq.values, rs.where(liq).rank(axis=1, pct=True).values

    def jumps(res):
        gaps = defaultdict(list)
        for j, s in enumerate(C.columns):
            for p0 in days.searchsorted(sorted(res[s])) if res.get(s) else ():
                for i in (p0, p0 + 1):
                    if i < len(days) and J[i, j]:
                        if L[i, j] and j not in gaps[i]:
                            gaps[i].append(j)
                        break
        return {i: sorted(g, key=lambda j: -np.nan_to_num(R[i, j], nan=-1)) for i, g in gaps.items() if g}
    gaps = jumps(res)
    ro, rk = ok.values, rank.values
    passing = [sorted(np.flatnonzero(ro[i]), key=lambda j: -rk[i, j]) for i in range(len(days))]
    names = sorted({v for v in ind.values() if v})
    G = "GOLDBEES"
    gold = pd.DataFrame({"o": W["open"][G], "c": C[G]}).ffill()
    save = dict(days=days, syms=list(C.columns), O=W["open"].values, C=C.ffill().values, traded=C.notna().values, passing=passing, gaps=gaps, up=mk.values, liq=L, ind=[names.index(ind[s]) if ind.get(s) else -1 for s in C.columns],
                     gold=gold.values, n5=n5.reindex(days).ffill().values, vx=vx.values.astype("float32"), rk=R.astype("float32"), raw=W["raw"].values.astype("float32"), value=W["value"].values.astype("float32"),
                     info=info, has=flags["has"])
    if os.environ.get("PARTS"):                                      # all results jumps, whatever the liquidity
        L = np.ones_like(L)
        save["gaps_all"] = {i: g for i, g in jumps(res).items()}
    pickle.dump(save, open(out, "wb"), protocol=4)
    if out_dead:
        more = {s: [(t - pd.Timedelta(hours=9, minutes=15)).normalize() for k in ("result", "bse") for t in filed[s].get(k, ())] for s in C.columns if s not in res and s in filed}
        pickle.dump({**save, "gaps": jumps({**res, **more})}, open(out_dead, "wb"), protocol=4)
    a = days.searchsorted(pd.Timestamp("2016-01-01"))
    print("passing a day", round(np.mean([len(p) for p in passing[a:]]), 2), "| uptrend", round(mk[a:].mean(), 3), "| gap-ups since 2016", sum(len(g) for i, g in gaps.items() if i >= a), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:4])
