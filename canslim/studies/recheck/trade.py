"""Own simulator for the rebuilt systems. Decide after today's close, trade at the next open. 0.3% a side on stocks, 0.1% on gold, idle cash earns nothing."""
import pickle

import numpy as np
import pandas as pd


def load(f):
    return pickle.load(open(f, "rb"))


def run(D, gold=True, gaps=True, start="2016-01-01", end="2026-12-18", cost=.003, gcost=.001, n=10, book=None, pick=None, drop=(), late=0, gap_order=None, gap_ok=None, no_buy=None, gold_on=None, idle_rate=0.0, cost_of=None, shut_buy=None, shut_sell=None, confirm=3, keep_rank=30, share=None, strong_first=None):
    """pick(i, k, rng-free) -> stocks bought instead of that day's gap-ups. gap_order(i, j) -> sort key (high first). gap_ok(i, j), no_buy(i, j): filters.
    cost_of(i, s): cost a side of a stock instead of `cost`. shut_buy / shut_sell[i, s]: no fill at that open (circuits).
    confirm: scans off the list before it is sold (live: 3). keep_rank: place that still counts as on the list (live: 30).
    strong_first: (test, "room" or None): gap-ups with test(i, j) are bought before the list's new stocks; "room": the holding with the smallest gain is sold if no slot is free.
    share: a list that receives the part in stocks, per day.
    gold_on[i]: hold gold after day i's close decision (else cash at idle_rate a year)."""
    days, O, C, ind = D["days"], D["O"], D["C"], D["ind"]
    a, b = days.searchsorted(pd.Timestamp(start)), days.searchsorted(pd.Timestamp(end), side="right")
    cash, grams, H, sells, buys, left, values = 1.0, 0.0, {}, {}, [], {}, []
    queue = {}
    for i in range(a, b):
        go, gc = D["gold"][i]
        if i > a:
            cash *= 1 + idle_rate / 250
            worth = cash + grams * D["gold"][i - 1][1] + sum(h["n"] * C[i - 1, s] for s, h in H.items())
            for s in [s for s in sells if O[i, s] == O[i, s] and not (shut_sell is not None and shut_sell[i, s])]:
                h = H.pop(s)
                got = h["n"] * O[i, s] * (1 - (cost_of(i - 1, s) if cost_of else cost))
                cash += got
                left[s] = i
                if book is not None:
                    book.append((s, h["gap0"], h["i"], i, h["e"], O[i, s], h["paid"], got, sells[s]))
                del sells[s]
            slot, power = worth / n, cash + grams * go * (1 - gcost)
            for s, isgap in buys:
                if O[i, s] != O[i, s] or (shut_buy is not None and shut_buy[i, s]) or s in H or power < slot / 2 or len(H) >= n + len(sells):
                    continue
                m = min(slot, power)
                H[s] = dict(n=m * (1 - (cost_of(i - 1, s) if cost_of else cost)) / O[i, s], e=O[i, s], top=O[i, s], bad=0, gap=isgap, gap0=isgap, i=i, paid=m)
                cash -= m
                power -= m
            want = gold and (gold_on is None or gold_on[i - 1])
            if cash < 0:                                            # sell just enough gold to pay for the stocks
                grams += cash / (go * (1 - gcost))
                cash = 0.0
            if want and cash > .01 * worth:
                grams += cash * (1 - gcost) / go
                cash = 0.0
            elif gold and not want and grams:
                cash += grams * go * (1 - gcost)
                grams = 0.0
        values.append(cash + grams * gc + sum(h["n"] * C[i, s] for s, h in H.items()))
        if share is not None:                                       # part of the portfolio in stocks at the close
            share.append(1 - (cash + grams * gc) / values[-1])
        # ---- after the close
        P = [s for s in D["passing"][i] if s not in drop]
        place = {s: r for r, s in enumerate(P)}
        for s, h in H.items():
            x = C[i, s]
            h["top"] = max(h["top"], x)
            if s in sells:
                continue
            if h["gap"] and s in place:
                h["gap"], h["bad"] = False, 0
            if x <= .92 * h["e"]:
                sells[s] = "stop"
            elif h["gap"]:
                if h["top"] > h["e"] and x <= .75 * h["top"]:
                    sells[s] = "trail"
            else:
                h["bad"] = 0 if place.get(s, 999) < keep_rank else h["bad"] + 1
                if h["bad"] >= confirm:
                    sells[s] = "rules"
        keep = [s for s in H if s not in sells]
        per = {}
        for s in keep:
            per[ind[s]] = per.get(ind[s], 0) + 1
        full = lambda s: ind[s] >= 0 and per.get(ind[s], 0) >= 3
        buys, free = [], n - len(keep)
        early = []
        if strong_first is not None and gaps:
            for s in D["gaps"].get(i, []):
                if not strong_first[0](i, s) or s in H or full(s) or i - left.get(s, -99) <= 10:
                    continue
                if free <= 0 and strong_first[1] == "room":
                    out = [h for h in H if h not in sells]
                    if not out:
                        break
                    w = min(out, key=lambda h: C[i, h] / H[h]["e"])
                    sells[w] = "made room"
                    per[ind[w]] = per.get(ind[w], 0) - 1
                    keep.remove(w)
                    free += 1
                if free <= 0:
                    break
                early.append((s, True))
                per[ind[s]] = per.get(ind[s], 0) + 1
                free -= 1
        if D["up"][i]:
            new = []
            for s in P:
                if len(new) == n:
                    break
                if s not in H and not full(s) and not (no_buy is not None and no_buy(i, s)):
                    new.append(s)
                    per[ind[s]] = per.get(ind[s], 0) + 1
            for s in sorted((s for s in keep if H[s]["gap"]), key=lambda s: C[i, s] / H[s]["e"])[:max(len(new) - free, 0)]:
                sells[s] = "made room"
                free += 1
            buys = [(s, False) for s in new[:max(free, 0)] if s not in {x for x, _ in early}]
        buys = early + buys
        if gaps:
            g = D["gaps"].get(i - late, [])
            if gap_ok is not None:
                g = [j for j in g if gap_ok(i - late, j)]
            if gap_order is not None:
                g = sorted(g, key=lambda j: -gap_order(i - late, j))
            if pick is not None and g:
                g = pick(i, len(g))
            keep = [s for s in H if s not in sells] + [s for s, _ in buys]
            per = {}
            for s in keep:
                per[ind[s]] = per.get(ind[s], 0) + 1
            free = n - len(keep)
            for s in g:
                if free <= 0:
                    break
                if s in keep or s in H or s in drop or full(s) or i - left.get(s, -99) <= 10:
                    continue
                buys.append((s, True))
                per[ind[s]] = per.get(ind[s], 0) + 1
                free -= 1
    if book is not None:
        for s, h in H.items():
            book.append((s, h["gap0"], h["i"], None, h["e"], C[b - 1, s], h["paid"], h["n"] * C[b - 1, s], "open"))
    return pd.Series(values, index=days[a:b])


def cagr(e):
    return ((e.iloc[-1] / e.iloc[0]) ** (365.25 / (e.index[-1] - e.index[0]).days) - 1) * 100


def stats(e):
    r = e.pct_change().dropna()
    return {"a year": cagr(e), "2016-19": cagr(e[:"2019"]), "2020-22": cagr(e["2020":"2022"]), "2023-26": cagr(e["2023":]), "worst fall": (e / e.cummax() - 1).min() * 100,
            "sharpe": r.mean() / r.std() * 252 ** .5}
