"""PLAN20: stocks that miss exactly one of the 8 rules. usage: python -m canslim.studies.grid.one_miss WORKDIR table | own | gold | hard SYSTEM WAY | luck SYSTEM WAY PART"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from canslim.studies.grid import engine as E

RULES = {"trend": "M_trend", "near the year's high": "M_prox_high>=0.85", "strongest 20%": "M_rs>=0.8", "quarterly profit +25%": "M_np_yoy>=25", "sales": "M_sales>=20",
         "3-year profit growth": "M_ttm_cagr3>=15", "ROE 20%": "M_roe>=20", "net margin up": "M_npm_up"}
N, PER, K, CONF, STOP, TRAIL = 10, 3, 30, 3, .08, .25


def setup(w):
    E.init(Path(w))
    b = np.asarray(E.arr("M_base"))
    P = {k: np.asarray(E.arr(v)) & b for k, v in RULES.items()}
    miss = np.where(b, sum((~p).astype("int8") for p in P.values()), 9).astype("int8")
    return b, P, miss


def ranked(m):
    r, c = np.nonzero(m)
    s = np.nan_to_num(np.asarray(E.arr("R_rs")[r, c], dtype="float64"), nan=-1)
    o = np.lexsort((c, -s, r))
    return [x.tolist() for x in np.split(c[o], np.searchsorted(r[o], np.arange(1, len(m))))]


def sim(lst, gap=None, fill=None, hold=None, idle="cash", cost=.003, drop=(), book=None):
    """lst[i]: stocks to buy at the close of day i, best first. hold[i, s]: may be held (None: within the first 30 of lst, as live).
    fill[i]: stocks for empty slots only (kind 2). Kinds: 0 list, 1 gap-up, 2 fill-in; 1 and 2 make room for the list."""
    O, C, ind, up = E.W["O"], E.W["C"], E.W["ind"], E.W["mk"][1]
    gap, drop, F = gap or {}, set(drop), E.W["fund"][idle] if idle != "cash" else None
    hold = memoryview(np.ascontiguousarray(hold)) if hold is not None else None
    cash, units, fresh, pos, buy, sell, last = 1.0, 0.0, 0.0, {}, [], {}, {}                  # pos: [kind, entry, shares, paid, fails, peak, day in]
    eq, T = [], len(lst)
    for i in range(T):
        if i:
            q = i - 1
            for s in list(sell):
                f = O[i, s]
                if f == f:
                    h = pos.pop(s)
                    cash += h[2] * f * (1 - cost)
                    last[s] = i
                    why = sell.pop(s)
                    if book is not None:
                        book.append((s, h[0], h[6], i, h[2] * f * (1 - cost) / h[3] - 1, why))
            t = F[0][i] if F and F[0][i] == F[0][i] else None
            equity = cash + sum(h[2] * C[q, s] for s, h in pos.items()) + ((units + fresh) * F[1][q] if F else 0)
            slot, free = equity / N, cash + (units * t * .999 if t else 0)
            for s, kind in buy:
                f = O[i, s]
                if s in pos or f != f or free < slot * .5 or len(pos) >= N + len(sell):
                    continue
                spend = min(slot, free)
                pos[s] = [kind, f, spend * (1 - cost) / f, spend, 0, f, i]
                cash, free = cash - spend, free - spend
            if t:
                if cash < -1e-12:
                    units -= min(units, -cash / (t * .999))
                    cash = 0.0
                units, fresh = units + fresh, 0.0
                if cash > equity * .01:
                    fresh, cash = cash * .999 / t, 0.0
        px = {s: C[i, s] for s in pos}
        eq.append(cash + ((units + fresh) * F[1][i] if F else 0) + sum(h[2] * px[s] for s, h in pos.items()))
        ok = [s for s in lst[i] if s not in drop] if drop else lst[i]
        rank = {s: r for r, s in enumerate(ok, 1)}
        for s, h in pos.items():
            x = px[s]
            h[5] = max(h[5], x) if x == x else h[5]
            if s in sell:
                continue
            if h[0] and s in rank:
                h[0], h[4] = 0, 0
            if h[0] == 1:
                if x <= h[1] * (1 - STOP):
                    sell[s] = "stop"
                elif h[5] > h[1] and x <= h[5] * (1 - TRAIL):
                    sell[s] = "trail"
            elif x <= h[1] * (1 - STOP):
                sell[s] = "stop"
            else:
                good = rank.get(s, 1000) <= K if hold is None or (fill is not None and h[0] == 0) else hold[i, s]
                h[4] = 0 if good else h[4] + 1
                if h[4] >= CONF:
                    if fill is not None and h[0] == 0 and hold[i, s]:
                        h[0], h[4] = 2, 0                                                    # misses one rule now: becomes a fill-in
                    else:
                        sell[s] = "rules"
        kept, groups, want = [s for s in pos if s not in sell], {}, []
        free = N - len(kept)
        def room(s, g):
            return not (g >= 0 and groups.get(g, 0) >= PER)
        if up[i]:
            for s in kept:
                groups[ind[s]] = groups.get(ind[s], 0) + 1
            for s in ok:
                if len(want) >= N:
                    break
                if s not in pos and room(s, ind[s]):
                    want.append(s)
                    groups[ind[s]] = groups.get(ind[s], 0) + 1
        for s in sorted((s for s in kept if pos[s][0]), key=lambda s: px[s] / pos[s][1])[:max(len(want) - free, 0)]:
            sell[s] = "made room"
            free += 1
        buy = [(s, 0) for s in want[:max(free, 0)]]
        for kind, new in ((1, gap.get(i, ())), (2, fill[i] if fill is not None and up[i] else ())):
            stay = [s for s in pos if s not in sell]
            free, groups = N - len(stay) - len(buy), {}
            taken = {s for s, _ in buy}
            for s in stay + list(taken):
                groups[ind[s]] = groups.get(ind[s], 0) + 1
            for s in new:
                if free <= 0:
                    break
                if s not in pos and s not in taken and s not in drop and (kind == 2 or i - last.get(s, -999) > 10) and room(s, ind[s]):
                    buy.append((s, kind))
                    groups[ind[s]] = groups.get(ind[s], 0) + 1
                    free -= 1
    if book is not None:
        book.extend((s, h[0], h[6], None, h[2] * C[T - 1, s] / h[3] - 1, "open") for s, h in pos.items())
    return np.array(eq)


def ways(miss):
    full, one, most = ranked(miss == 0), ranked(miss == 1), miss <= 1
    return {"today": (full, {}), "W1 one list": (ranked(most), dict(hold=most)), "W2 fill-in": (full, dict(hold=most, fill=one)),
            "W3 only one-miss": (one, dict(hold=most)), "W4 sell later": (full, dict(hold=most))}


cg = lambda s: ((s.iloc[-1] / s.iloc[0]) ** (365.25 / (s.index[-1] - s.index[0]).days) - 1) * 100


def show(v):
    s = pd.Series(v, E.W["idx"])
    return f"{cg(s):5.1f} a year, worst fall {(s / s.cummax() - 1).min() * 100:.1f} | 16-22 {cg(s[:'2022']):.1f}, 23-26 {cg(s['2023':]):.1f}, 2026 {(s.iloc[-1] / s[:'2025'].iloc[-1] - 1) * 100:+.1f}"


def about(b):
    r = np.array([x[4] for x in b])
    return f"{len(b)} buys, {np.mean(r > 0):.0%} at a profit, average {r.mean():+.1%}"


if __name__ == "__main__":
    base, P, miss = setup(sys.argv[1])
    job, idx, syms = sys.argv[2], E.W["idx"], E.W["syms"]
    if job == "table":
        w = Path(sys.argv[1])
        O, C = np.load(w / "X_O.npy"), np.load(w / "X_C.npy")
        n, h = len(idx), 126
        e = np.full(C.shape, np.nan)
        e[:n - 1 - h] = C[1 + h:] / O[1:n - h] - 1
        avg, first = np.nanmean(np.where(base, e, np.nan), 1), np.r_[True, idx.month[1:] != idx.month[:-1]][:, None]
        G = {"passes all 8": miss == 0, "misses exactly one": miss == 1, **{f"  misses only: {k}": (miss == 1) & ~p for k, p in P.items()}, "misses exactly two": miss == 2, "misses three or more": (miss > 2) & base}
        print("a day, middle:", {k: int(np.median(m.sum(1))) for k, m in list(G.items())[:2]}, "| on the last day", idx[-1].date(), int((miss[-1] == 0).sum()), int((miss[-1] == 1).sum()))
        print(f"{'':40} {'cases':>6} | extra 6m, middle | +50%  -20% | 16-22, 23-26 | t")
        for k, g in G.items():
            i, j = np.nonzero(g & first)
            x, raw = e[i, j] - avg[i], e[i, j]
            good = np.isfinite(raw)
            s = pd.Series(x, idx[i])
            m = s.groupby(s.index.to_period("M")).mean().dropna()
            r = m.values - m.mean()
            v = (r @ r + 2 * sum((1 - q / 6) * (r[q:] @ r[:-q]) for q in range(1, 6))) / len(m) ** 2
            print(f"{k:40} {good.sum():6} | {np.nanmean(x):+6.1%} {np.nanmedian(x):+6.1%} | {(raw[good] >= .5).mean():4.0%} {(raw[good] <= -.2).mean():5.0%} | {s[:'2022'].mean():+6.1%} {s['2023':].mean():+6.1%} | {m.mean() / v ** .5 if v > 0 else np.nan:.1f}")
        raise SystemExit
    system = job if job in ("own", "gold") else sys.argv[3]
    kw = dict(idle="gold", gap=E.gaps("base", "rs")) if system == "gold" else {}
    if job in ("own", "gold"):
        ref = E.run({} if system == "gold" else {"gap": "none", "idle": "cash"})
        print("==", "picks + gap-ups + gold" if system == "gold" else "our own system")
        for k, (l, a) in ways(miss).items():
            bk = []
            v = sim(l, **a, **({"idle": "gold"} if k[:2] == "W3" and kw else kw), book=bk)
            if k == "today":
                print("  same as the engine:", bool(np.allclose(v, ref, rtol=1e-9)))
            print(f"  {k:18} {show(v)} | {about(bk)}")
            if k[:2] in ("W1", "W2"):
                one = [x for x in bk if miss[x[2] - 1, x[0]] == 1 and x[1] != 1]
                print(f"  {'':18} of these bought while missing one rule: {about(one)}; Laurus {[(str(idx[x[2]].date()), f'{x[4]:+.0%}') for x in bk if syms[x[0]] == 'LAURUSLABS']}")
    elif job == "hard":                                                                         # years, falls, money in stocks, double costs, without the 5 best
        W = ways(miss)
        out, yr = {}, lambda v: (pd.concat([pd.Series([1.0], [pd.Timestamp("2015-12-31")]), pd.Series(v, idx).resample("YE").last()]).pct_change().dropna() * 100).round(0).astype(int).tolist()
        for k in ("today", "W1 one list", "W4 sell later"):
            l, a = W[k]
            bk = []
            v = sim(l, **a, **kw, book=bk)
            s = pd.Series(v, idx)
            low = (s / s.cummax()).idxmin()
            days = sum((x[3] or len(idx)) - x[2] for x in bk)
            best = pd.Series([x[4] for x in bk], [x[0] for x in bk]).groupby(level=0).sum().sort_values(ascending=False).index[:5]
            print(f"{k}\n  years 2016-26 {yr(v)}\n  worst fall from {s[:low].idxmax().date()} to {low.date()} | stocks held on average {days / len(idx):.1f} of 10 | held {np.median([(x[3] or len(idx)) - x[2] for x in bk]):.0f} days (middle) | sold at the stop {np.mean([x[5] == 'stop' for x in bk]):.0%}")
            print(f"  double costs        {show(sim(l, **a, **kw, cost=.006))}\n  without its 5 best  {show(sim(l, **a, **kw, drop=best))} {[syms[j] for j in best]}")
        print("today, without the first-30 limit", show(sim(W["today"][0], **kw, hold=miss == 0)))
