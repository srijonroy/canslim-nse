"""E3 (PLAN11.md): what happens after a promoter sells 1%+ to funds in bulk deals (RPEL, 23 Dec 2026)? usage: python promoter_blocks.py EVENTS.pkl"""
import glob
import json
import pickle
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "delivery"))
FUND = re.compile(r"MUTUAL FUND|\bMF\b|INSURANCE|\bLIC\b|PENSION|PROVIDENT|SOVEREIGN|GOVERNMENT|NORGES|MONETARY|ABU DHABI|UNIVERSITY|\bFUNDS?\b|\bTRUST\b|\bSICAV\b|\bICAV\b|INVESTMENT AUTHORITY|ASSET MANAGEMENT|\bAMC\b|ALTERNATIVE|\bAIF\b")
words = lambda s: frozenset(w for w in re.sub(r"[^A-Z ]", " ", s.upper()).split() if w not in ("MR", "MRS", "MS", "SHRI", "SMT", "PVT", "PRIVATE", "LTD", "LIMITED", "LLP", "THE", "AND"))

prom, base = defaultdict(set), defaultdict(list)
for f in glob.glob("data/events/pit/*.json"):
    a = json.load(open(f, encoding="utf-8"))
    for r in a if isinstance(a, list) else a.get("data", []):
        s = r["symbol"].replace("&", "and")
        if "romoter" in (r.get("personCategory") or ""):
            prom[s].add(words(r.get("acqName") or ""))
        try:
            n, p = float(r["afterAcqSharesNo"]), float(r["afterAcqSharesPer"])
            if p >= .5:
                base[s].append((pd.to_datetime(r["date"], format="mixed"), n / p * 100))
        except Exception:
            pass
rows = []
for f in glob.glob("data/events/bulk/*.json"):
    rows += [(r["BD_SYMBOL"].replace("&", "and"), r["BD_DT_DATE"], r["BD_CLIENT_NAME"].upper(), r["BD_BUY_SELL"], float(r["BD_QTY_TRD"]), float(r["BD_TP_WATP"])) for r in json.load(open(f, encoding="utf-8"))["rows"]]
B = pd.DataFrame(rows, columns=["s", "d", "who", "side", "q", "p"]).drop_duplicates()
B["d"] = pd.to_datetime(B.d, format="%d-%b-%Y")
B["promoter"] = [any(len(w) > 1 and w == x for x in prom.get(s, ())) for s, w in zip(B.s, B.who.map(words))]
B["fund"] = B.who.str.contains(FUND)
E = []
for (s, d), g in B.groupby(["s", "d"]):
    sold, got = g[(g.side == "SELL") & g.promoter].q.sum(), g[(g.side == "BUY") & g.fund].q.sum()
    if sold and got >= .3 * sold and base.get(s):
        n = min(base[s], key=lambda z: abs((z[0] - d).days))[1]
        if sold / n >= .01:
            E.append((s, d, sold / n))
E = pd.DataFrame(E, columns=["s", "d", "part"])
print("bulk-deal rows", len(B), "| promoter sells", int(((B.side == "SELL") & B.promoter).sum()), "| events (1%+ sold, funds took 30%+ of it)", len(E))

from events import H, excess
D = pickle.load(open(sys.argv[1], "rb"))
at = {s: j for j, s in enumerate(D["syms"])}
E["i"], E["j"] = D["days"].searchsorted(E.d), E.s.map(at)
E = E.dropna(subset=["j"]).astype({"j": int})
E = E[(E.i < len(D["days"]) - 1)]
E = E[[bool(D["liq"][i, j]) for i, j in zip(E.i, E.j)]].sort_values("i")
E = E[~(E.groupby("j").i.diff() < 63)]                                 # one event per stock and quarter
x = excess(D, list(zip(E.i, E.j)))
for h in H:
    E[h] = [x.get((i, j, h), np.nan) for i, j in zip(E.i, E.j)]
E["day"] = [D["day"][i, j] for i, j in zip(E.i, E.j)]
E["high"] = [D["C"][i, j] / np.nanmax(D["C"][max(0, i - 252):i + 1, j]) for i, j in zip(E.i, E.j)]


def show(t, n):
    s = f"  {n:30s} n={len(t):3d}"
    for h in H:
        v = t[h].dropna()
        m = v.clip(-1, 2)
        s += f" | {h:3d} sessions: median {v.median() * 100:5.1f}%, mean {m.mean() * 100:5.1f}%, ahead {(v > 0).mean():.0%}, t {m.mean() / m.std() * len(m) ** .5:4.1f}" if len(v) > 4 else ""
    print(s)


print("return after the next open, minus the median stock of the same size")
for n, a, b in (("2016-20", "2016", "2020"), ("2021-26", "2021", "2026"), ("all", "2016", "2026")):
    show(E[(E.d >= a) & (E.d < str(int(b) + 1))], n)
show(E[E.day >= .05], "stock rose 5%+ that day")
show(E[(E.high >= .85)], "within 15% of its high")
print(E[E.d >= "2025"][["s", "d", "part", "day", 21, 63]].tail(12).round(3).to_string(index=False))
