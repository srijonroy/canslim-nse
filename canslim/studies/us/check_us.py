"""Checks of the US tables, before any test. usage: python -m canslim.studies.us.check_us US.npz MKTDIR part   (part: days | holes | splits | dead | yahoo)"""
import sys

import numpy as np
import pandas as pd

Z = np.load(sys.argv[1])
MK, PART = sys.argv[2], sys.argv[3]
days, syms = pd.DatetimeIndex(Z["days"]), Z["syms"]
C, RC, RV = Z["C"], Z["RC"], Z["RV"]
T, N = C.shape
money = pd.DataFrame(RC * RV).rolling(50, min_periods=40).median().values                    # typical dollars traded a day
LIQ = np.nan_to_num(money) >= 20e6

if PART == "days":
    q = pd.read_parquet(f"{MK}/QQQ.parquet").index
    q = q[(q >= days[0]) & (q <= days[-1])]
    print("days | missing against Yahoo's QQQ calendar:", [str(d.date()) for d in q.difference(days)], "| extra:", [str(d.date()) for d in days.difference(q)])
    k = pd.Series(np.isfinite(C).sum(1), days)
    m = k.rolling(21, center=True, min_periods=5).median()
    print("days | stocks a day: first", int(k.iloc[0]), "last", int(k.iloc[-1]), "| days with over 3% fewer than usual:", {str(d.date()): f"{k[d]} vs {m[d]:.0f}" for d in k[k < .97 * m].index})
    print("days | stocks trading $20m+ a day, by year end:", {int(y): int(LIQ[np.where(days.year == y)[0][-1]].sum()) for y in range(2016, 2027)})
if PART == "holes":
    a = np.isfinite(C)
    first, last = a.argmax(0), T - 1 - a[::-1].argmax(0)
    out = []
    for j in np.where(LIQ.any(0))[0]:
        x = np.where(a[:, j])[0]
        g = np.diff(x)
        for i in np.where(g > 3)[0]:
            if LIQ[x[i], j]:
                out.append((syms[j], str(days[x[i]].date()), str(days[x[i + 1]].date()), int(g[i])))
    one = sum(int(((~a[first[j]:last[j] + 1, j]) & (np.r_[False, LIQ[first[j]:last[j], j]])).sum()) for j in np.where(LIQ.any(0))[0])
    print(f"holes | liquid stocks {int(LIQ.any(0).sum())}, single missing days while liquid {one} of {int(LIQ.sum())} | holes over 3 days: {len(out)}", out[:25])
if PART == "splits":
    c = pd.DataFrame(C).ffill(limit=3).values
    r = c[1:] / c[:-1] - 1
    rr = RC[1:] / RC[:-1]
    ok = LIQ[:-1] & np.isfinite(r)
    big = np.argwhere(ok & ((r > 1) | (r < -.6)))
    print(f"splits | liquid stock-days with more than +100% or -60%: {len(big)}")
    for i, j in big:
        x = 1 + r[i, j]
        near = min((abs(np.log(x / f)), f) for f in [2, 3, 4, 5, 6, 7, 8, 10, 15, 20, 25, 30, 40, 50, 100, 1 / 2.5, 1 / 3, 1 / 4, 1 / 5, 1 / 10, 1 / 20])
        nxt = c[min(i + 6, T - 1), j] / c[i + 1, j]
        print(f"   {syms[j]:6} {days[i + 1].date()} {r[i, j]:+8.0%}  price {RC[i, j]:.2f} -> {RC[i + 1, j]:.2f}  volume x{RV[i + 1, j] / max(np.nanmean(RV[max(0, i - 20):i + 1, j]), 1):.1f}  {'LIKE A SPLIT' if near[0] < .04 and RV[i + 1, j] < 3 * np.nanmean(RV[max(0, i - 20):i + 1, j]) else ''}")
    back = np.argwhere(ok[:-1] & (np.abs(r[:-1]) > .25) & (np.abs((1 + r[:-1]) * (1 + r[1:]) - 1) < .02))
    print("splits | jumps over 25% undone the next day:", [(syms[j], str(days[i + 1].date()), f"{r[i, j]:+.0%}") for i, j in back][:30])
if PART == "dead":
    a = np.isfinite(C)
    last = T - 1 - a[::-1].argmax(0)
    was = LIQ.any(0)
    gone = was & (last < T - 10)
    print("dead | once-liquid stocks:", int(was.sum()), "of which stopped trading:", int(gone.sum()), "| by year", pd.Series(days[last[gone]].year).value_counts().sort_index().to_dict())
    for names in (["SIVB", "SIVBQ"], ["FRC", "FRCB"], ["SBNY", "SBNYP"], ["BBBY", "BBBYQ"], ["WE", "WEWKQ"], ["LK", "LKNCY"], ["HTZ", "HTZGQ"], ["CHK", "CHKAQ"], ["NKLA", "NKLAQ"], ["FTCH", "FTCHQ"], ["RAD", "RADCQ"], ["SPCE"], ["TWTR"], ["ATVI"], ["TUP", "TUPBQ"], ["SAVE", "SAVEQ"],
                  ["BIG", "BIGGQ"], ["SUNE", "SUNEQ"], ["VRX", "BHC"], ["JCP", "JCPNQ"], ["SHLD", "SHLDQ"], ["DNR"], ["WLL"], ["MNK", "MNKKQ"], ["CELG"], ["RHT"], ["LNKD"], ["XLNX"], ["SGEN"], ["ENDP", "ENDPQ"], ["SI", "SICP"], ["LUMN"], ["META"], ["FB"]):
        s = []
        for n in names:
            j = np.where(syms == n)[0]
            if len(j):
                x = np.where(a[:, j[0]])[0]
                p = C[x, j[0]]
                s.append(f"{n} {days[x[0]].date()}..{days[x[-1]].date()} ({len(x)} days) high {p.max():.1f} last {p[-1]:.2f}")
        print("dead |", " ; ".join(s) if s else f"{names} NOT IN THE DATA")
if PART == "yahoo":
    import yfinance as yf
    rng = np.random.default_rng(3)
    live = np.where(LIQ[-1] & LIQ[T // 2])[0]
    pick = sorted(rng.choice(live, 60, replace=False))
    y = yf.download([str(syms[j]).replace(".", "-") for j in pick], start="2016-01-01", end="2026-12-11", progress=False, auto_adjust=False)["Close"]
    y.index = pd.DatetimeIndex(y.index).tz_localize(None).normalize()
    n = bad = 0
    ex, tot = [], []
    for j in pick:
        t = str(syms[j]).replace(".", "-")
        if t not in y or y[t].notna().sum() < 100:
            ex.append((t, "not on Yahoo"))
            continue
        a_ = pd.Series(C[:, j], days).dropna()
        z = pd.concat([a_, y[t]], axis=1, keys=["a", "y"]).dropna()
        d = z.pct_change().dropna()
        b = d[(d.a - d.y).abs() > .01]
        n, bad = n + len(d), bad + len(b)
        ex += [(t, str(k.date()), f"{v.a:+.1%} vs {v.y:+.1%}") for k, v in b[(b.a - b.y).abs() > .05].iterrows()]
        tot.append((z.a.iloc[-1] / z.a.iloc[0]) / (z.y.iloc[-1] / z.y.iloc[0]) - 1)
    print(f"yahoo | {len(tot)} random stocks, {n} days: daily change differs by over 1 point on {bad} | over 5 points: {ex[:20]} | whole-period gain differs by over 2%: {sum(abs(t) > .02 for t in tot)}")
