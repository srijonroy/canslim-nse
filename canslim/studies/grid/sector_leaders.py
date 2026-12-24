"""PLAN21: leading stocks from the strongest sectors. usage: python -m canslim.studies.grid.sector_leaders WORKDIR table | own | gold | hard SYSTEM WAY | luck SYSTEM WAY PART"""
import json
import sys

import numpy as np
import pandas as pd

from canslim.studies.grid import engine as E
from canslim.studies.grid.one_miss import about, cg, ranked, setup, sim


def labels():
    """Sector number per stock: the grid's own, gaps filled from data/fundamentals (labels added on 2026-12-24)."""
    names, out = list(E.W["names"]), []
    for s, g in zip(E.W["syms"], E.W["ind"]):
        if g < 0:
            try:
                x = json.load(open(f"data/fundamentals/{s}.json", encoding="utf-8")).get("industry") or []
            except FileNotFoundError:
                x = []
            if x:
                if x[-1] not in names:
                    names.append(x[-1])
                g = names.index(x[-1])
        out.append(g)
    return np.array(out), names


def sectors(ind, deal=None):
    """(day x sector strength 0-1, day x stock rank inside its sector). deal: a random generator that hands the strengths to the wrong sectors."""
    u = np.asarray(E.arr("M_uni"))
    rs = pd.DataFrame(np.where(u, np.asarray(E.arr("R_rs"), dtype="float64"), np.nan)).rank(axis=1, pct=True)
    has = ind >= 0
    g = rs.loc[:, has].T.groupby(ind[has])
    mean, n = g.mean().T, g.count().T
    st = mean.where(n >= 5).rank(axis=1, pct=True).reindex(columns=range(ind.max() + 1)).values
    if deal is not None:
        big = np.flatnonzero(np.isfinite(st).any(0))
        mixed = st.copy()
        mixed[:, big] = st[:, deal.permutation(big)]
        st = mixed
    place = np.full(u.shape, np.nan)
    place[:, has] = g.rank(ascending=False, method="first").T.values
    return st, place


def ways(miss, P, ind, deal=None):
    st, place = sectors(ind, deal)
    strong = np.zeros(miss.shape, bool)
    has = ind >= 0
    strong[:, has] = np.nan_to_num(st[:, ind[has]]) >= .8
    lead = np.nan_to_num(place, nan=99) <= 3
    full, price, most = miss == 0, P["trend"] & P["near the year's high"] & P["strongest 20%"], miss <= 1
    a, b = ranked(full & strong), ranked(full & ~strong)
    lists = dict(hold=full)                                                                  # held as today: passes every rule
    return {"today": (ranked(full), {}), "S1 only strong sectors": (a, lists), "S2 strong sectors first": ([x + y for x, y in zip(a, b)], lists), "S3 only sector leaders": (ranked(full & lead), lists),
            "S4 leaders, price only": (ranked(price & strong & lead), dict(hold=price)), "S5 list + leaders that miss one": (ranked(full | (miss == 1) & strong & lead), dict(hold=most))}, strong, lead, price, full


def show(v):
    s = pd.Series(v, E.W["idx"])
    p = s[:"2025"]
    return f"{cg(p):5.1f} / {(p / p.cummax() - 1).min() * 100:.1f} | 16-20 {cg(s[:'2020']):.1f}, 21-25 {cg(s['2021':'2025']):.1f} | 2026 {(s.iloc[-1] / p.iloc[-1] - 1) * 100:+.1f}"


if __name__ == "__main__":
    base, P, miss = setup(sys.argv[1])
    job, idx, syms = sys.argv[2], E.W["idx"], E.W["syms"]
    ind, names = labels()
    old = list(E.W["ind"])
    E.W["ind"] = ind.tolist()                                                                 # the 3-per-industry limit sees the filled labels too
    if job == "table":
        from pathlib import Path
        w = Path(sys.argv[1])
        O, C = np.load(w / "X_O.npy"), np.load(w / "X_C.npy")
        _, strong, lead, price, full = ways(miss, P, ind)
        n, h = len(idx), 126
        e = np.full(C.shape, np.nan)
        e[:n - 1 - h] = C[1 + h:] / O[1:n - h] - 1
        avg, first = np.nanmean(np.where(base, e, np.nan), 1), np.r_[True, idx.month[1:] != idx.month[:-1]][:, None]
        st, _ = sectors(ind)
        last = pd.Series(st[-1], names[:st.shape[1]] if len(names) >= st.shape[1] else None).dropna().sort_values(ascending=False)
        print("labels filled:", sum(a < 0 <= b for a, b in zip(old, ind)), "still none:", int((ind < 0).sum()), "| sectors ranked a day, middle", int(np.median(np.isfinite(st).sum(1))), "| strongest on", idx[-1].date(), list(last.index[:6]))
        print("list stocks a day in strong sectors", round((full & strong).sum(1).mean(), 1), "of", round(full.sum(1).mean(), 1), "| leaders", round((full & lead).sum(1).mean(), 1), "| leaders of strong sectors passing the price rules", round((price & strong & lead).sum(1).mean(), 1))
        G = {"our list": full, "  in strong sectors": full & strong, "  in other sectors": full & ~strong, "  sector leaders": full & lead, "  not leaders": full & ~lead,
             "price rules": price, "  leaders of strong sectors": price & strong & lead, "  strong sectors, not leaders": price & strong & ~lead, "  leaders of other sectors": price & ~strong & lead, "  neither": price & ~strong & ~lead,
             "miss one, leaders of strong sectors": (miss == 1) & strong & lead, "miss one, all others": (miss == 1) & ~(strong & lead)}
        print(f"{'':38} {'cases':>6} | extra 6m, middle | +50%  -20% | 16-20, 21-25 | t")
        for k, g in G.items():
            i, j = np.nonzero(g & first)
            x, raw = e[i, j] - avg[i], e[i, j]
            good = np.isfinite(raw)
            s = pd.Series(x, idx[i])
            m = s.groupby(s.index.to_period("M")).mean().dropna()
            r = m.values - m.mean()
            v = (r @ r + 2 * sum((1 - q / 6) * (r[q:] @ r[:-q]) for q in range(1, 6))) / len(m) ** 2
            print(f"{k:38} {good.sum():6} | {np.nanmean(x):+6.1%} {np.nanmedian(x):+6.1%} | {(raw[good] >= .5).mean():4.0%} {(raw[good] <= -.2).mean():5.0%} | {s[:'2020'].mean():+6.1%} {s['2021':'2025'].mean():+6.1%} | {m.mean() / v ** .5 if v > 0 else np.nan:.1f}")
        raise SystemExit
    system = job if job in ("own", "gold") else sys.argv[3]
    kw = dict(idle="gold", gap=E.gaps("base", "rs")) if system == "gold" else {}
    if job in ("own", "gold"):
        print("==", "picks + gap-ups + gold" if system == "gold" else "our own system", "(a year / worst fall, 2016-25)")
        for k, (l, a) in ways(miss, P, ind)[0].items():
            bk = []
            print(f"  {k:32} {show(sim(l, **a, **kw, book=bk))} | {about(bk)}")
    elif job == "hard":
        W, out = ways(miss, P, ind)[0], {}
        for k in ("today", next(x for x in W if x.startswith(sys.argv[4]))):
            l, a = W[k]
            bk = []
            v = pd.Series(sim(l, **a, **kw, book=bk), idx)
            best = pd.Series([x[4] for x in bk], [x[0] for x in bk]).groupby(level=0).sum().sort_values(ascending=False).index[:5]
            yr = (pd.concat([pd.Series([1.0], [pd.Timestamp("2015-12-31")]), v.resample("YE").last()]).pct_change().dropna() * 100).round(0).astype(int).tolist()
            print(f"{system} {k}: {show(v)}\n  years {yr}\n  double costs       {show(sim(l, **a, **kw, cost=.006))}\n  without its 5 best {show(sim(l, **a, **kw, drop=best))} {[syms[j] for j in best]}")
    else:
        rng, out = np.random.default_rng(int(sys.argv[5])), []                                # S2 only: the sector strengths go to the wrong sectors
        st, _ = sectors(ind)
        big, has, full = np.flatnonzero(np.isfinite(st).any(0)), ind >= 0, miss == 0
        for _ in range(int(sys.argv[6])):
            mixed, strong = st.copy(), np.zeros(miss.shape, bool)
            mixed[:, big] = st[:, rng.permutation(big)]
            strong[:, has] = np.nan_to_num(mixed[:, ind[has]]) >= .8
            v = sim([x + y for x, y in zip(ranked(full & strong), ranked(full & ~strong))], hold=full, **kw)
            out.append(cg(pd.Series(v, idx)[:"2025"]))
        print(" ".join(f"{x:.2f}" for x in out))
