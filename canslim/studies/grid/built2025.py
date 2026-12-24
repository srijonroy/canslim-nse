"""PLAN18: rules chosen on 2016-2025, then 2026. usage: python -m canslim.studies.grid.built2025 WORKDIR pick | sample PART PARTS"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from canslim.studies.grid import engine as E
from canslim.studies.grid.sweep import KEYS


def configs(w):
    return [E.BASE] + [c for kind in ("wide", "near") for f in sorted(w.glob(f"grid_{kind}_*.json")) for c in json.load(open(f))]


def year(cfg, drop=()):
    """2026 from cash: (return, worst fall, trades as rows of the engine's book)."""
    s, b = int(E.W["idx"].searchsorted(pd.Timestamp("2026-01-01"))), []
    x = np.asarray(E.run(cfg, start=s, book=b, drop=drop), dtype=float)
    return (x[-1] / x[0] - 1) * 100, (x / np.maximum.accumulate(x) - 1).min() * 100, b


if __name__ == "__main__":
    w, job = Path(sys.argv[1]), sys.argv[2]
    E.init(w)
    C, idx, cupid = configs(w), E.W["idx"], E.W["syms"].index("CUPID")
    if job == "pick":
        X = np.load(w / "grid_all.npy", mmap_mode="r")
        e, m = (idx.searchsorted(pd.Timestamp(d), side="right") - 1 for d in ("2025-12-31", "2020-12-31"))
        Z = np.array(X[:, :e + 1], dtype="float32")
        last = np.array(X[:, -1])
        g1, g2, r = Z[:, m] / Z[:, 0], Z[:, e] / Z[:, m], Z[:, e] / Z[:, 0]
        f = np.concatenate([(z / np.maximum.accumulate(z, axis=1) - 1).min(axis=1) for z in np.array_split(Z, 20)])
        y26 = last / Z[:, e] - 1
        print(f"all {len(C) - 1} rule sets in 2026: made money {np.mean(y26[1:] > 0):.0%}, middle {np.median(y26[1:]):+.1%}, worst tenth below {np.quantile(y26[1:], .1):+.1%}, best tenth above {np.quantile(y26[1:], .9):+.1%}")
        own = {**E.BASE, "gap": "none", "idle": "cash"}
        for name, base, fam in (("picks + gap-ups + gold", E.BASE, np.arange(1, len(C))), ("our own system", own, np.array([i for i, c in enumerate(C) if c["gap"] == "none" and c["idle"] == "cash"]))):
            x = np.asarray(E.run(base), dtype=float)
            b1, b2, bf = x[m] / x[0], x[e] / x[m], (x[:e + 1] / np.maximum.accumulate(x[:e + 1]) - 1).min()
            ok = fam[(g1[fam] > b1) & (g2[fam] > b2) & (f[fam] >= bf - .03)]
            o = ok[np.argsort(-r[ok])]
            v = lambda c: (lambda a: f"{a[0]:+.1f}% (worst fall {a[1]:.1f})")(year(c))
            print(f"\n== {name}: {len(fam)} rule sets, {len(o)} qualify | made money in 2026: {np.mean(y26[fam] > 0):.0%}, middle {np.median(y26[fam]):+.1%}\n  live rules, 2026 from cash: {v(base)}")
            rows = []
            for i in o[:20]:
                a, fa, b = year(C[i])
                got = [z for z in b if z[0] == cupid]
                rows.append((a, fa, year(C[i], drop=(cupid,))[0], bool(got)))
            R = pd.DataFrame(rows, columns=["2026", "fall", "without CUPID", "bought CUPID"])
            years = (idx[e] - idx[0]).days / 365.25
            print(f"  best on 2016-25 ({(r[o[0]] ** (1 / years) - 1) * 100:.1f}% a year then): 2026 {R['2026'][0]:+.1f}%, worst fall {R.fall[0]:.1f}, bought CUPID {R['bought CUPID'][0]}, without it {R['without CUPID'][0]:+.1f}%")
            print("  its rules differ in:", {k: C[o[0]][k] for k in KEYS if C[o[0]][k] != base[k]})
            print(f"  20 best on 2016-25: 2026 average {R['2026'].mean():+.1f}%, made money {(R['2026'] > 0).sum()} of {len(R)}, lowest {R['2026'].min():+.1f}, highest {R['2026'].max():+.1f} | bought CUPID {R['bought CUPID'].sum()} | without CUPID average {R['without CUPID'].mean():+.1f}%, made money {(R['without CUPID'] > 0).sum()}")
    else:
        part, parts = int(sys.argv[3]), int(sys.argv[4])
        out = []
        for i in np.random.default_rng(18).choice(np.arange(1, len(C)), 400, replace=False)[part::parts]:
            a, _, b = year(C[i])
            z = [t for t in b if t[0] == cupid]
            out.append((a, bool(z), year(C[i], drop=(cupid,))[0] if z else a))
        print(json.dumps(out))
