"""PLAN19: ROE on the last four known quarters, look-alikes of Laurus and Wockhardt, where the big winners came from.
usage: python -m canslim.studies.grid.fresh_roe WORKDIR OUT.npy mask | groups | winners | test | luck PART
If four quarters in a row are not known, the yearly ROE is used as before."""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, "canslim/studies/recheck")
import rebuild as R  # noqa: E402

DAY, ME = pd.Timedelta(days=1), pd.offsets.MonthEnd


def events(a):
    """[(date known, ROE on four quarters or None, yearly ROE or None)] of one company, from the same parser as the rebuild."""
    import json
    s, filed = a
    path = f"data/fundamentals/{s}.json"
    if not Path(path).exists():
        return s, []
    import inspect
    src = inspect.getsource(R.earnings)
    cut = src[:src.index("    ev, run = [], 0")] + "    return Q, known, an, bal\n"
    ns = dict(R.__dict__)
    exec(cut, ns)
    try:
        Q, known, an, bal = ns["earnings"](path, filed)
    except Exception:
        return s, []
    eq, rs = R.line(bal, "Equity Capital"), R.line(bal, "Reserves")
    worth = {k: eq.get(k, 0) + rs.get(k, 0) for k in an if (k in eq or k in rs) and eq.get(k, 0) + rs.get(k, 0)}
    at = sorted({known[q] for q in known} | {k + 60 * DAY for k in worth})
    out = []
    for t in at:
        ks = [k for k in worth if k + 60 * DAY <= t]
        if not ks:
            continue
        k = max(ks)
        qs = [q for q in known if known[q] <= t]
        q = max(qs) if qs else None
        four = [q - ME(3 * i) for i in range(4)] if q is not None else []
        ttm = sum(Q[z][1] for z in four) if four and all(z in Q for z in four) else None
        out.append((t, None if ttm is None else ttm / worth[k], an[k] / worth[k]))
    return s, out


if __name__ == "__main__":
    from canslim.studies.grid import engine as E
    w, npy, job = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
    E.init(w)
    idx, syms = E.W["idx"], E.W["syms"]
    if job == "mask":
        F = pd.read_parquet("data/events/result_filings.parquet")
        filed = {s: {k: [pd.Timestamp(t) for t in np.sort(z.ts.values)] for k, z in g.groupby("kind")} for s, g in F[F.sym.isin(syms)].groupby("sym")}
        T = np.full((len(idx), len(syms)), np.nan, dtype="float32")
        Y = T.copy()
        with ProcessPoolExecutor(5) as p:
            for s, ev in p.map(events, [(s, filed.get(s, {})) for s in syms], chunksize=40):
                j = syms.index(s)
                for t, x, y in ev:
                    i = idx.searchsorted(t)
                    T[i:, j], Y[i:, j] = (y if x is None else x), y
        np.save(npy, np.stack([T, Y]))
        old = np.asarray(E.arr("M_roe>=20"))
        b = np.asarray(E.arr("M_base"))
        print("days with ROE", f"{np.isfinite(T[b]).mean():.0%}", "| yearly figure agrees with the grid's rule on", f"{((Y >= .2) == old)[b].mean():.1%}", "| pass yearly", f"{old[b].mean():.0%}, pass fresh {(T >= .2)[b].mean():.0%}")
        j = syms.index("LAURUSLABS")
        z = pd.Series(T[:, j], idx).resample("QE").last()["2024":]
        print("Laurus fresh ROE", (z * 100).round(1).set_axis([f"{d:%Y-%m}" for d in z.index]).to_dict())
        raise SystemExit
    T, Y = np.load(npy)
    a = lambda n: np.asarray(E.arr(n))
    b, price = a("M_base"), a("M_trend") & a("M_prox_high>=0.85") & a("M_rs>=0.8")
    np_, sales, cagr, roe, npm = a("M_np_yoy>=25"), a("M_sales>=20"), a("M_ttm_cagr3>=15"), a("M_roe>=20"), a("M_npm_up")
    O, C = np.load(w / "X_O.npy"), np.load(w / "X_C.npy")
    n = len(idx)
    if job == "groups":
        fwd = {}
        for h in (63, 126):
            e = np.full(C.shape, np.nan)
            e[:n - 1 - h] = C[1 + h:] / O[1:n - h] - 1
            fwd[h] = e
        avg = {h: np.nanmean(np.where(b, e, np.nan), 1) for h, e in fwd.items()}
        first = np.r_[True, idx.month[1:] != idx.month[:-1]][:, None]
        rest = np_ & sales & npm
        G = {"any liquid company": b, "A all our rules": price & rest & cagr & roe, "B Laurus type: only ROE fails": price & rest & cagr & ~roe & b, "  B1 fresh ROE is 20%+": price & rest & cagr & ~roe & b & (T >= .2),
             "  B2 fresh ROE also under 20%": price & rest & cagr & ~roe & b & ~(T >= .2), "C only 3-year growth fails": price & rest & ~cagr & roe & b,
             "D Wockhardt type: weak or no profit": price & ~np_ & (Y < .10) & b, "E price rules, any company": price & b}
        print(f"{'':38} {'cases':>6} | extra 3m, 6m | middle case 6m | +50% in 6m  -20% in 6m | extra 6m 16-22, 23-26 | t")
        for k, g in G.items():
            i, j = np.nonzero(g & first)
            x3, x6, raw = fwd[63][i, j] - avg[63][i], fwd[126][i, j] - avg[126][i], fwd[126][i, j]
            ok = np.isfinite(raw)
            s = pd.Series(x6, idx[i])
            m = s.groupby(s.index.to_period("M")).mean().dropna()
            r = m.values - m.mean()
            v = (r @ r + 2 * sum((1 - q / 6) * (r[q:] @ r[:-q]) for q in range(1, 6))) / len(m) ** 2
            print(f"{k:38} {ok.sum():6} | {np.nanmean(x3):+6.1%} {np.nanmean(x6):+6.1%} | {np.nanmedian(x6):+6.1%} | {(raw[ok] >= .5).mean():6.0%} {(raw[ok] <= -.2).mean():10.0%} | {s[:'2022'].mean():+6.1%} {s['2023':].mean():+6.1%} | {m.mean() / v ** .5 if v > 0 else np.nan:.1f}")
    elif job == "winners":
        full = price & np_ & sales & cagr & roe & npm
        v1 = price & np_ & sales & cagr & (T >= .2) & npm
        gap = np.zeros(b.shape, bool)
        for i, g in E.gaps("base", "rs").items():
            gap[i, list(g)] = True
        rows = []
        for y in range(2016, 2026):
            for m in (1, 7):
                i = idx.searchsorted(pd.Timestamp(y, m, 1))
                if i + 251 >= n:
                    continue
                ch = C[i + 251] / C[i] - 1
                for j in np.flatnonzero(b[i] & np.isfinite(ch)):
                    s = slice(i, i + 126)
                    rows.append((y, ch[j] >= 1, full[s, j].any(), v1[s, j].any(), price[s, j].any(), gap[s, j].any(), (Y[i, j] < .1), ch[j]))
        W = pd.DataFrame(rows, columns=["year", "doubled", "our list", "list with fresh ROE", "price rules", "results gap-up", "weak ROE at the start", "change"])
        print("liquid companies at each start", len(W), "| doubled within 12 months", int(W.doubled.sum()), f"({W.doubled.mean():.1%})")
        cols = ["our list", "list with fresh ROE", "price rules", "results gap-up", "weak ROE at the start"]
        print("share of the doublers that showed it in the first 6 months:", {c: f"{W[W.doubled][c].mean():.0%}" for c in cols})
        print("share of all other companies:", {c: f"{W[~W.doubled][c].mean():.0%}" for c in cols})
        print("chance of doubling if it showed it:", {c: f"{W[W[c]].doubled.mean():.0%}" for c in cols})
    else:
        orig, fresh = E.arr, T >= .2
        OWN = {"gap": "none", "idle": "cash"}

        def rules(m):
            E.passing.cache_clear()
            E.arr = (lambda q: m if q == "M_roe>=20" else orig(q)) if m is not None else orig
        st = lambda x: (lambda s: f"{cg(s):.1f} / {(s / s.cummax() - 1).min() * 100:.1f} (16-22 {cg(s[:'2022']):.1f}, 23-26 {cg(s['2023':]):.1f}, 2026 {(s.iloc[-1] / s[:'2025'].iloc[-1] - 1) * 100:+.0f})")(pd.Series(np.asarray(x, float), idx))
        cg = lambda s: ((s.iloc[-1] / s.iloc[0]) ** (365.25 / (s.index[-1] - s.index[0]).days) - 1) * 100
        if job == "test":
            for name, cfg in (("picks + gap-ups + gold", {}), ("our own system", OWN)):
                bk, b1 = [], []
                rules(None); d = E.run(cfg, book=bk); d2 = E.run(cfg, cost=.006)
                rules(fresh); f = E.run(cfg, book=b1); f2 = E.run(cfg, cost=.006)
                best = lambda k: [s for s, _ in sorted(((s, sum(t[7] / t[6] - 1 for t in k if t[0] == s)) for s in {t[0] for t in k}), key=lambda z: -z[1])[:5]]
                print(f"{name}\n  today {st(d)}, trades {len(bk)}\n  V1    {st(f)}, trades {len(b1)}\n  double costs: today {st(d2)}\n                V1    {st(f2)}")
                x, y = best(bk), best(b1)
                fx = E.run(cfg, drop=y); rules(None); print(f"  without each side's 5 best: today {st(E.run(cfg, drop=x))}\n                              V1    {st(fx)}   ({[syms[s] for s in y]})")
                L = [(syms[t[0]], str(idx[t[2]].date()), f"{t[7] / t[6] - 1:+.0%}") for t in b1 if syms[t[0]] in ("LAURUSLABS", "WOCKPHARMA")]
                print("  Laurus / Wockhardt trades with V1:", L)
        else:                                                                   # luck: as many random extra stocks that pass the price rules
            rng, old = np.random.default_rng(int(sys.argv[4])), a("M_roe>=20")
            core = price & np_ & sales & cagr & npm
            lost, extra = core & old & ~fresh, (core & fresh & ~old).sum(1)
            out = []
            per = 21                                                            # a random stock stays on the list for a month, like a real one
            for _ in range(20):
                m = old & ~lost
                for i in range(0, n, per):
                    k = int(round(extra[i:i + per].mean()))
                    pool = np.flatnonzero(price[i] & ~(core[i] & old[i]) & b[i] & ~(core[i] & fresh[i]))
                    if k and len(pool):
                        m[i:i + per, rng.choice(pool, min(k, len(pool)), replace=False)] |= True
                E.passing.cache_clear()
                add = m & ~old
                keep = {q: a(q) for q in ("M_np_yoy>=25", "M_sales>=20", "M_ttm_cagr3>=15", "M_npm_up")}
                E.arr = lambda q, m=m, add=add, keep=keep: m if q == "M_roe>=20" else keep[q] | add if q in keep else orig(q)
                out.append(cg(pd.Series(np.asarray(E.run({}), float), idx)))
            print(" ".join(f"{x:.2f}" for x in out))
