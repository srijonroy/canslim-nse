"""Fast copy of canslim.gapfill.simulate on memory-mapped arrays, with every rule as a knob (plan: data/tune/grid/PLAN.md).
Day by day the same order of events as the original: fills at today's open for yesterday's signals, then today's close decides.
BASE = the live rules of "picks + gap-ups + gold" (D). Parity with the original is checked by studies/grid/parity.py."""
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

BASE = dict(prox=.85, np_yoy=25, sales=20, cagr3=15, roe=20, rs=.80, npm_up=1, trend=1, turnover=0, ext=0, rank="rs",
            n=10, per_ind=3, hold="rules", keep_rank=30, confirm=3, stop=.08, trail=0, buy_when="uptrend", sell_when="never", cool=0, size="equal",
            gap="base", gap_rank="rs", gap_stop=.08, gap_trail=.25, gap_days=0, gap_slots=99, gap_way="gives", gap_when="always", idle="gold")
GRID = dict(
    prox=[.75, .80, .85, .90, .95], np_yoy=[None, 10, 15, 25, 40, 60], sales=[None, 10, 15, 20, 30], cagr3=[None, 0, 15, 25], roe=[None, 10, 15, 20, 25],
    rs=[.70, .80, .90, .95], npm_up=[0, 1], trend=[0, 1], turnover=[0, 1e8, 2.5e8], ext=[0, .15, .25, .40],
    rank=["rs", "mom_12_1", "mom_6_1", "risk_adj", "near_high", "earnings", "rs+earnings", "calm", "surprise", "small"],
    n=[5, 7, 10, 12, 15, 20], per_ind=[2, 3, 5, 99], hold=["rules", "trend", "above200", "above50", "rs60+200"], keep_rank=[15, 30, 60, 999], confirm=[1, 3, 5, 10],
    stop=[.06, .08, .10, .12, .15, .20, 0], trail=[0, .15, .20, .25, .35], buy_when=["always", "uptrend", "confirmed", "above200", "above50"],
    sell_when=["never", "correction", "below200"], cool=[0, 10, 20], size=["equal", "calmer=bigger"],
    gap=["none", "base", "loose", "tight", "huge volume", "big day", "with growth", "strong stock"], gap_rank=["rs", "volume", "day gain"], gap_stop=[.06, .08, .10, .12, .15],
    gap_trail=[.15, .20, .25, .35, 0], gap_days=[0, 60, 120], gap_slots=[99, 5, 3], gap_way=["gives", "keeps"], gap_when=["always", "uptrend"],
    idle=["cash", "gold", "nifty", "half_gold_nifty"])
GAPS = {"base": (1.03, 1.07, 3), "loose": (1.02, 1.05, 2), "tight": (1.04, 1.10, 4), "huge volume": (1.03, 1.07, 5), "big day": (1.03, 1.10, 3),
        "with growth": (1.03, 1.07, 3), "strong stock": (1.03, 1.07, 3)}
BUY = {"always": 0, "uptrend": 1, "confirmed": 2, "above200": 3, "above50": 4}
W = {}


def init(w):
    w = Path(w)
    W["dir"] = w
    m = json.load(open(w / "meta.json"))
    W.update(dates=m["dates"], syms=m["syms"], ind=m["ind"], idx=pd.to_datetime(m["dates"]), names=m["ind_names"])
    W["O"], W["C"], W["V"] = (memoryview(np.load(w / f"X_{k}.npy", mmap_mode="r")) for k in ("O", "C", "vol60"))
    W["mk"] = [list(map(bool, r)) for r in np.load(w / "mk.npy")]
    W["G"] = pd.read_parquet(w / "gaps.parquet")
    W["fund"] = {f.stem[2:]: np.load(f).tolist() for f in w.glob("F_*.npy")}
    for f in (arr, passing, gaps):
        f.cache_clear()


@lru_cache(None)
def arr(n):
    return np.load(W["dir"] / (n.replace(">=", "_ge_").replace("<=", "_le_").replace("+", "_and_") + ".npy"), mmap_mode="r")


@lru_cache(64)
def passing(prox, np_yoy, sales, cagr3, roe, rs, npm_up, trend, turnover, ext, rank, seed=None):
    """[[stock numbers that pass, best first] per day]"""
    m = np.array(arr("M_trend") if trend else arr("M_base"))
    for k, v in (("prox_high", prox), ("np_yoy", np_yoy), ("sales", sales), ("ttm_cagr3", cagr3), ("roe", roe), ("rs", rs)):
        if v is not None:
            m &= arr(f"M_{k}>={v}")
    if npm_up:
        m &= arr("M_npm_up")
    if turnover:
        m &= arr(f"M_turnover>={turnover}")
    if ext:
        m &= arr(f"M_ext50<={ext}")
    r, c = np.nonzero(m)
    s = np.random.default_rng(seed).random(len(r)) if seed is not None else np.nan_to_num(np.asarray(arr(f"R_{rank}")[r, c], dtype="float64"), nan=-1)
    o = np.lexsort((c, -s, r))
    return [x.tolist() for x in np.split(c[o], np.searchsorted(r[o], np.arange(1, len(m))))]


@lru_cache(64)
def gaps(kind, rank, late=0, seed=None):
    if kind == "none":
        return {}
    a, b, v = GAPS[kind]
    G = W["G"]
    g = G[(G.og >= a) & (G.cg >= b) & (G.vx >= v)].sort_values(["kid", "n"]).drop_duplicates("kid").drop_duplicates(["i", "j"])
    g = g[g.u]
    if kind == "with growth":
        g = g[g.np_yoy >= 25]
    if kind == "strong stock":
        g = g[g.rs >= .7]
    key = {"rs": "rs", "volume": "vx", "day gain": "cg"}[rank]
    g = g.assign(sym=[W["syms"][j] for j in g.j]).sort_values(["i", key, "sym"], ascending=[True, False, True])
    out = g.groupby("i").j.apply(list).to_dict()
    if seed is not None:
        rng, u = np.random.default_rng(seed), arr("M_uni")
        out = {i: [int(x) for x in rng.choice(np.flatnonzero(u[i]), len(x), replace=False)] for i, x in out.items()}
    return {i + late: x for i, x in out.items()}


def run(cfg=None, cost=.003, fund_cost=.001, late=0, gap_late=0, drop=(), seed=None, gap_seed=None, start=0, end=None, book=None, fund=None):
    """Daily value of 1 rupee (array over the scan dates from `start`). late: stocks and gap-ups are bought a day late.
    book: a list that receives (stock, kind, day in, day out, price in, price out, paid, got, why)."""
    p = {**BASE, **(cfg or {})}
    O, C, V, ind = W["O"], W["C"], W["V"], W["ind"]
    ok_all = passing(*(p[k] for k in ("prox", "np_yoy", "sales", "cagr3", "roe", "rs", "npm_up", "trend", "turnover", "ext", "rank")), seed)
    gap = gaps(p["gap"], p["gap_rank"], gap_late, gap_seed)
    N, per, K, conf, stop, trail, cool = p["n"], p["per_ind"], p["keep_rank"], p["confirm"], p["stop"], p["trail"], p["cool"]
    gstop, gtrail, gdays, gslots, way, equal = p["gap_stop"], p["gap_trail"], p["gap_days"], p["gap_slots"], p["gap_way"] == "gives", p["size"] == "equal"
    buy_ok = W["mk"][BUY[p["buy_when"]]]
    gap_ok = W["mk"][BUY[p["gap_when"]]]
    out_now = {"never": None, "correction": W["mk"][1], "below200": W["mk"][3]}[p["sell_when"]]
    hold = {"rules": None, "trend": "M_trend", "above200": "M_above200", "above50": "M_above50", "rs60+200": "M_above200"}[p["hold"]]
    hold = memoryview(arr(hold)) if hold else None
    hold2 = memoryview(arr("M_rs>=0.6")) if p["hold"] == "rs60+200" else None
    F = (fund or W["fund"][p["idle"]]) if p["idle"] != "cash" else None
    ff, fc = F if F else (None, None)
    drop = set(drop)
    T = len(ok_all) if end is None else end
    cash, pos, buy, sell, last_exit, units, fresh = 1.0, {}, [], {}, {}, 0.0, 0.0          # pos: [kind, entry, shares, paid, nfail, peak, day in]
    eq = np.empty(T - start)
    wait = []
    for i in range(start, T):
        if i > start:
            q = i - 1
            for s in list(sell):
                f = O[i, s]
                if f != f:
                    continue
                h = pos.pop(s)
                got = h[2] * f * (1 - cost)
                cash += got
                last_exit[s] = i
                why = sell.pop(s)
                if book is not None:
                    book.append((s, h[0], h[6], i, h[1], f, h[3], got, why))
            t = ff[i] if F and ff[i] == ff[i] else None
            equity = cash + sum(h[2] * C[q, s] for s, h in pos.items())
            if F:
                equity += (units + fresh) * fc[q]
            slot, free = equity / N, cash + (units * t * (1 - fund_cost) if t else 0.0)
            if late:
                buy, wait = wait, buy
            for s, kind in buy:
                f = O[i, s]
                if s in pos or f != f:
                    continue
                want = slot
                if not equal:
                    v = V[q, s]
                    want = slot * (min(max(.027 / v, .5), 1.5) if v == v and v > 0 else 1.0)
                if free < want * .5 or len(pos) >= N + len(sell):
                    continue
                spend = min(want, free)
                pos[s] = [kind, f, spend * (1 - cost) / f, spend, 0, f, i]
                cash -= spend
                free -= spend
            if t:
                if cash < -1e-12:
                    units -= min(units, -cash / (t * (1 - fund_cost)))
                    cash = 0.0
                units, fresh = units + fresh, 0.0
                if cash > equity * .01:
                    fresh, cash = cash * (1 - fund_cost) / t, 0.0
        px = {s: C[i, s] for s in pos}
        eq[i - start] = cash + ((units + fresh) * fc[i] if F else 0.0) + sum(h[2] * px[s] for s, h in pos.items())
        ok = ok_all[i] if not drop else [s for s in ok_all[i] if s not in drop]
        rank = {s: r for r, s in enumerate(ok, 1)}
        run_out = out_now is not None and not out_now[i]
        for s, h in pos.items():
            x = px[s]
            if x > h[5]:
                h[5] = x
            if s in sell:
                continue
            if h[0] and s in rank:
                h[0], h[4] = 0, 0
            if h[0]:
                if gstop and x <= h[1] * (1 - gstop):
                    sell[s] = "stop"
                elif gtrail and h[5] > h[1] and x <= h[5] * (1 - gtrail):
                    sell[s] = "trail"
                elif gdays and i - h[6] >= gdays:
                    sell[s] = "time"
            elif stop and x <= h[1] * (1 - stop):
                sell[s] = "stop"
            elif run_out:
                sell[s] = "market"
            elif trail and h[5] > h[1] and x <= h[5] * (1 - trail):
                sell[s] = "trail"
            else:
                if hold is None:
                    good = rank.get(s, 1000) <= K
                else:
                    good = hold[i, s] and (hold2 is None or hold2[i, s])
                h[4] = 0 if good else h[4] + 1
                if h[4] >= conf:
                    sell[s] = "rules"
        kept, groups, want = [s for s in pos if s not in sell], {}, []
        free = N - len(kept)
        if buy_ok[i]:
            for s in kept:
                g = ind[s]
                groups[g] = groups.get(g, 0) + 1
            for s in ok:
                if len(want) >= N:
                    break
                g = ind[s]
                if s not in pos and not (g >= 0 and groups.get(g, 0) >= per) and not (cool and i - last_exit.get(s, -999) <= cool):
                    want.append(s)
                    groups[g] = groups.get(g, 0) + 1
            if way:
                weak = sorted((s for s in kept if pos[s][0]), key=lambda s: px[s] / pos[s][1])
                for s in weak[:max(len(want) - free, 0)]:
                    sell[s] = "made room"
                    free += 1
        buy = [(s, 0) for s in want[:max(free, 0)]]
        new = gap.get(i)
        if new and gap_ok[i]:
            stay = [s for s in pos if s not in sell]
            free = N - len(stay) - len(buy)
            room = gslots - sum(pos[s][0] for s in stay)
            groups = {}
            for s in stay + [s for s, _ in buy]:
                g = ind[s]
                groups[g] = groups.get(g, 0) + 1
            taken = {s for s, _ in buy}
            for s in new:
                if free <= 0 or room <= 0:
                    break
                g = ind[s]
                if s not in pos and s not in taken and s not in drop and i - last_exit.get(s, -999) > 10 and not (g >= 0 and groups.get(g, 0) >= per):
                    buy.append((s, 1))
                    groups[g] = groups.get(g, 0) + 1
                    free -= 1
                    room -= 1
    if book is not None:
        for s, h in pos.items():
            book.append((s, h[0], h[6], None, h[1], C[T - 1, s], h[3], h[2] * C[T - 1, s], "open"))
    return eq
