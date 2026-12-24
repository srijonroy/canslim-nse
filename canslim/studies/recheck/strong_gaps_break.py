"""Tries to break F2 of PLAN16 (strong results gap-ups get a slot at once). usage: python strong_gaps_break.py LIVE.pkl PARTS.npz MKTDIR part   (part: a | random0..random3)"""
import contextlib
import io
import sys

with contextlib.redirect_stdout(io.StringIO()):
    from strong_gaps import A, B, D, L, cagr, dd, np, pd, rk, run
PART = sys.argv[4]
go = lambda s, d=D, start=A, **k: run(d, start=start, end=B, shut_buy=L.G["up"], shut_sell=L.G["down"], strong_first=s, **k)
at = lambda q: (lambda i, j: rk[i - 1, j] >= q, "room")
two = lambda a, b: f"{cagr(a):.1f} / {dd(a):.1f} (16-22 {cagr(a[:'2022']):.1f}, 23-26 {cagr(a['2023':]):.1f}) against {cagr(b):.1f} / {dd(b):.1f} (16-22 {cagr(b[:'2022']):.1f}, 23-26 {cagr(b['2023':]):.1f})"
if PART == "a":
    bk, b0 = [], []
    f, d = go(at(.8), book=bk), go(None, book=b0)
    print("F2 against D today:", two(f, d))
    for q in (0, .6, .7, .9):
        print(f"  strength {q:.0%}+ instead of 80%:", two(go(at(q)), d))
    print("  double costs:", two(go(at(.8), cost=.006), go(None, cost=.006)))
    print("  gap-ups bought a day late:", two(go(at(.8), {**D, "gaps": {i + 1: g for i, g in D["gaps"].items()}}), go(None, {**D, "gaps": {i + 1: g for i, g in D["gaps"].items()}})))
    pnl = {}
    for x in bk:
        if x[1] and rk[x[2] - 1, x[0]] >= .8:
            pnl[x[0]] = pnl.get(x[0], 0) + x[7] / x[6] - 1
    best = sorted(pnl, key=pnl.get)[-3:]
    print("  without its 3 best strong gap-ups", [D["syms"][s] for s in best], two(go(at(.8), drop=best), go(None, drop=best)))
    y = lambda e: pd.concat([pd.Series([1.0], [pd.Timestamp("2015-12-31")]), e.resample("YE").last()]).pct_change().dropna().mul(100).round(1)
    print("  by year, F2:", y(f).tolist(), "\n           D:", y(d).tolist(), "\n  ahead in", int((y(f) > y(d)).sum()), "of 11 years")
    s = [str(t.date()) for t in pd.date_range("2016-01-01", "2024-07-01", freq="6MS")]
    g = [cagr(go(at(.8), start=t)) - cagr(go(None, start=t)) for t in s]
    print("  started every half year, points a year ahead:", np.round(g, 1).tolist(), "| ahead in", sum(x > 0 for x in g), "of", len(g))
    r = [x[7] / x[6] - 1 for x in bk if x[1] and rk[x[2] - 1, x[0]] >= .8]
    print("  strong gap-ups bought", len(r), "at a profit", f"{np.mean(np.array(r) > 0):.0%}", "average", f"{np.mean(r):+.1%}", "| all other trades average", f"{np.mean([x[7] / x[6] - 1 for x in bk if not (x[1] and rk[x[2] - 1, x[0]] >= .8)]):+.1%}")
    end = len(D["days"])
    held = np.zeros(end)
    for x in bk:
        held[x[2]:x[3] or end] += 1
    print("  most stocks held at once", int(held.max()))
else:
    rng = np.random.default_rng(int(PART[-1]))
    price = L.G["P"]["price"] & D["liq"] & D["traded"]
    out = []
    for _ in range(25):                                                     # same days, same number, random strong stocks that did not jump on results
        G, mark = {}, set()
        for i, g in D["gaps"].items():
            keep = [j for j in g if rk[i - 1, j] < .8]
            n = len(g) - len(keep)
            pool = np.setdiff1d(np.flatnonzero(price[i] & (rk[i] >= .8)), g)
            new = [int(j) for j in rng.choice(pool, min(n, len(pool)), replace=False)] if n and len(pool) else []
            mark |= {(i, j) for j in new}
            G[i] = new + keep
        out.append(cagr(go((lambda i, j: (i, j) in mark, "room"), {**D, "gaps": G})))
    print(" ".join(f"{x:.2f}" for x in out))
