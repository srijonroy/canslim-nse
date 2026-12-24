"""One change at a time, and the grid. usage: python -m canslim.studies.grid.sweep WORKDIR one | wide N PART PARTS | near N PART PARTS | time"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from canslim.studies.grid import engine as E

KEYS = list(E.GRID)
ENTRY = ["prox", "np_yoy", "sales", "cagr3", "roe", "rs", "npm_up", "trend", "turnover", "ext", "rank"]


def draw(kind, n):
    """n combinations. Entry rules are drawn once for every 4 trading-rule sets (the lists are the slow part)."""
    rng, out = np.random.default_rng({"wide": 1, "near": 2}[kind]), []
    pick = lambda k: E.BASE[k] if kind == "near" and rng.random() < 2 / 3 else E.GRID[k][rng.integers(len(E.GRID[k]))]
    while len(out) < n:
        e = {k: pick(k) for k in ENTRY}
        out += [{**e, **{k: pick(k) for k in KEYS if k not in ENTRY}} for _ in range(4)]
    return out[:n]


def stats(x, idx):
    """x: daily value, idx: dates. a year / worst fall in each period"""
    y = lambda a, b: (x[idx.searchsorted(pd.Timestamp(a), side="right") - 1] if a else x[0], x[idx.searchsorted(pd.Timestamp(b), side="right") - 1])
    out = {}
    for n, a, b in (("all", None, "2026-12-18"), ("16-19", None, "2019-12-31"), ("20-22", "2019-12-31", "2022-12-31"), ("16-22", None, "2022-12-31"), ("23-26", "2022-12-31", "2026-12-18")):
        i, j = (0 if a is None else idx.searchsorted(pd.Timestamp(a), side="right") - 1), idx.searchsorted(pd.Timestamp(b), side="right") - 1
        z = x[i:j + 1]
        out[n] = ((z[-1] / z[0]) ** (365.25 / (idx[j] - idx[i]).days) - 1) * 100
        out[f"fall {n}"] = (z / np.maximum.accumulate(z) - 1).min() * 100
    r = np.diff(x) / x[:-1]
    out["sharpe"] = r.mean() / r.std() * 252 ** .5 if r.std() else 0
    return out


if __name__ == "__main__":
    w, job = Path(sys.argv[1]), sys.argv[2]
    E.init(w)
    t0 = time.time()
    if job == "one":
        rows = [{"knob": "(D as it is)", "value": "", **stats(E.run(), E.W["idx"])}]
        for k in KEYS:
            for v in E.GRID[k]:
                if v != E.BASE[k]:
                    b = []
                    rows.append({"knob": k, "value": str(v), **stats(E.run({k: v}, book=b), E.W["idx"]), "trades": len(b)})
        pd.DataFrame(rows).to_csv("data/tune/grid/one_at_a_time.csv", index=False)
        print(len(rows), "runs", round(time.time() - t0), "s")
    elif job == "time":
        for kind in ("wide", "near"):
            t = time.time()
            for c in draw(kind, 60):
                E.run(c)
            print(kind, "60 runs", round(time.time() - t, 1), "s", flush=True)
    else:
        n, part, parts = int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
        C = draw(job, n)
        a, b = n * part // parts // 4 * 4, (n * (part + 1) // parts // 4 * 4 if part + 1 < parts else n)
        X = np.stack([E.run(c).astype("float32") for c in C[a:b]])
        np.save(w / f"grid_{job}_{part:02d}.npy", X)
        json.dump(C[a:b], open(w / f"grid_{job}_{part:02d}.json", "w"))
        print(job, part, len(X), round(time.time() - t0), "s", flush=True)
