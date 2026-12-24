"""Would a lower liquidity limit help? Plan: data/tune/better-system/PLAN12.md. usage: python less_traded.py LIVE.pkl PARTS.npz"""
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from trade import cagr, load, run

END, CR = "2026-10-15", 1e7
G = {}


def init(a, b):
    D, P = load(a), dict(np.load(b))
    pc = np.vstack([np.full((1, D["C"].shape[1]), np.nan), D["C"][:-1]])
    with np.errstate(invalid="ignore"):
        G.update(D=D, P=P, up=(D["O"] >= 1.045 * pc) & (D["O"] >= P["H"] * .9999), down=(D["O"] <= .955 * pc) & (D["O"] <= P["L"] * 1.0001))


def world(lo, hi=1e18):
    """The rules with another liquidity band: lists, RS ranks and gap-ups all recomputed."""
    D, P = G["D"], G["P"]
    with np.errstate(invalid="ignore"):
        liq = P["base"] & (P["med"] >= lo) & (P["med"] < hi)
    full = pd.DataFrame(P["rs"]).where(P["base"] & (P["med"] >= min(lo, 3 * CR)) & P["has"]).rank(axis=1, pct=True).values      # RS against all stocks above the limit
    ok = liq & P["has"] & P["good"] & P["price"] & (full >= .8)
    allrs = pd.DataFrame(P["rs"]).where(P["base"] & (P["med"] >= min(lo, 3 * CR))).rank(axis=1, pct=True).values
    passing = [sorted(np.flatnonzero(ok[i]), key=lambda j: -full[i, j]) for i in range(len(ok))]
    gaps = {i: sorted((j for j in g if liq[i, j]), key=lambda j: -np.nan_to_num(allrs[i, j], nan=-1)) for i, g in D["gaps_all"].items()}
    return {**D, "passing": passing, "gaps": {i: g for i, g in gaps.items() if g}}, ok


def one(job):
    name, lo, hi, both, times = job
    D, ok = world(lo, hi)
    med = G["P"]["med"]

    def cost(i, s):
        m = med[i, s]
        c = .003 if m >= 3 * CR else .006 if m >= CR else .010 if m >= .25 * CR else .015
        return c if times == 1 or m >= 3 * CR else c * times
    book = []
    e = run(D, gold=both, gaps=both, end=END, cost_of=cost if times else None, shut_buy=G["up"], shut_sell=G["down"], book=book)
    small = [b for b in book if med[b[2] - 1, b[0]] < 3 * CR]
    r = [b[5] / b[4] - 1 for b in small]
    a = D["days"].searchsorted(pd.Timestamp("2016-01-01"))
    return {"version": name, "a year": cagr(e), "2016-22": cagr(e[:"2022"]), "2023-26": cagr(e["2023":]), "worst fall": (e / e.cummax() - 1).min() * 100, "pass a day": ok[a:].sum(1).mean(),
            "buys": len(book), "less-traded": len(small), "their avg %": np.mean(r) * 100 if r else np.nan, "won %": np.mean(np.array(r) > 0) * 100 if r else np.nan}


def dead():
    """Stocks that pass the price rules, with and without earnings figures: how many, and the next 6 months."""
    D, P = G["D"], G["P"]
    full = pd.DataFrame(P["rs"]).where(P["base"] & (P["med"] >= .1 * CR)).rank(axis=1, pct=True).values
    a, b = D["days"].searchsorted(pd.Timestamp("2016-01-01")), len(D["days"]) - 130
    out = []
    for n, lo, hi in (("3 crore+", 3, 1e9), ("1-3 crore", 1, 3), ("25 lakh-1 crore", .25, 1), ("10-25 lakh", .1, .25)):
        for i in range(a, b, 21):
            for j in np.flatnonzero(P["base"][i] & P["price"][i] & (full[i] >= .8) & (P["med"][i] >= lo * CR) & (P["med"][i] < hi * CR)):
                if D["O"][i + 1, j] > 0:
                    out.append((n, P["has"][max(i - 250, 0):, j].any(), D["C"][i + 126, j] / D["O"][i + 1, j] - 1, not D["traded"][i + 126:, j].any()))
    T = pd.DataFrame(out, columns=["band", "figures", "r", "gone"])
    print("\nstocks passing the price rules, monthly: next 6 months")
    print(T.groupby(["band", "figures"], sort=False).agg(n=("r", "size"), mean=("r", lambda z: z.clip(-1, 3).mean() * 100), median=("r", lambda z: z.median() * 100), gone=("gone", lambda z: z.mean() * 100)).round(1).to_string())


def spreads():
    """Corwin-Schultz high-low estimate of the bid-ask spread, 2023-26: are the assumed costs fair?"""
    P, D = G["P"], G["D"]
    a = D["days"].searchsorted(pd.Timestamp("2023-01-01"))
    H, L, C = (pd.DataFrame(x[a:]).astype(float) for x in (P["H"], P["L"], D["C"]))
    adj = (L - C.shift()).clip(lower=0) + (H - C.shift()).clip(upper=0)                 # overnight gaps taken out
    h2, l2 = H - adj, L - adj
    beta = np.log(H.shift() / L.shift()) ** 2 + np.log(h2 / l2) ** 2
    gamma = np.log(np.maximum(H.shift(), h2) / np.minimum(L.shift(), l2)) ** 2
    k = 3 - 2 * 2 ** .5
    al = (np.sqrt(2 * beta) - np.sqrt(beta)) / k - np.sqrt(gamma / k)
    s = (2 * (np.exp(al) - 1) / (1 + np.exp(al))).clip(lower=0)
    m, b = P["med"][a:] / CR, P["base"][a:]
    print("\nestimated half spread a side (median stock-month mean):", {n: f"{np.nanmedian(s.where(b & (m >= lo) & (m < hi)).rolling(21, min_periods=10).mean().iloc[::21].values) / 2:.2%}"
                                                                  for n, lo, hi in (("10 crore+", 10, 1e9), ("3-10", 3, 10), ("1-3", 1, 3), ("25 lakh-1", .25, 1), ("10-25 lakh", .1, .25))})


def today():
    D, P = G["D"], G["P"]
    i = len(D["days"]) - 1
    W, ok = world(.1 * CR)
    print("\nlast day", D["days"][i].date(), "less-traded stocks passing the price rules:", int((P["base"][i] & P["price"][i] & (P["med"][i] < 3 * CR) & (P["med"][i] >= .1 * CR)).sum()),
          "| all rules, on the earnings we have:", [(D["syms"][j], round(P["med"][i, j] / CR, 2)) for j in W["passing"][i] if P["med"][i, j] < 3 * CR])


if __name__ == "__main__":
    a = sys.argv[1:3]
    jobs = []
    for both, t in ((False, "A"), (True, "D")):
        for n, lo in (("3 crore (now)", 3), ("1 crore", 1), ("50 lakh", .5), ("25 lakh", .25), ("10 lakh", .1)):
            jobs += [(f"{t} {n}", lo * CR, 1e18, both, 1)] + ([(f"{t} {n}, double cost", lo * CR, 1e18, both, 2)] if n in ("1 crore", "25 lakh") else [])
        jobs += [(f"{t} only 25 lakh to 3 crore", .25 * CR, 3 * CR, both, 1), (f"{t} only 1 to 3 crore", 1 * CR, 3 * CR, both, 1)]
    with ProcessPoolExecutor(2, initializer=init, initargs=a) as ex:
        R = pd.DataFrame(ex.map(one, jobs)).set_index("version")
    print(R.round(1).to_string())
    R.to_csv("data/tune/better-system/less_traded.csv")
    init(*a)
    n5 = pd.Series(G["D"]["n5"], index=G["D"]["days"]).ffill()["2016":END]
    print("Nifty 500", round(cagr(n5), 1), round(cagr(n5[:"2022"]), 1), round(cagr(n5["2023":]), 1))
    dead()
    spreads()
    today()
