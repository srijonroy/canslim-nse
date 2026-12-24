"""Contenders, walk-forward and luck checks (plan: data/tune/grid/PLAN.md, steps 3 to 5).
usage: python -m canslim.studies.grid.choose WORKDIR load | pick | walk | luck"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from canslim.studies.grid import engine as E
from canslim.studies.grid.sweep import KEYS, stats

OUT = Path("data/tune/grid")


def load(w):
    """One table row per combination + month-end values. Row 0 = D."""
    C, X, half = [E.BASE], [E.run().astype("float32")[None]], ["D"]
    for kind in ("wide", "near"):
        for f in sorted(w.glob(f"grid_{kind}_*.npy")):
            x, c = np.load(f), json.load(open(f.with_suffix(".json")))
            assert len(x) == len(c)
            X.append(x), C.extend(c), half.extend([kind] * len(c))
    X, idx = np.concatenate(X), E.W["idx"]
    at = lambda d: idx.searchsorted(pd.Timestamp(d), side="right") - 1
    T = pd.DataFrame(C)
    T.insert(0, "half", half)
    for n, a, b in (("all", 0, len(idx) - 1), ("16-19", 0, at("2019-12-31")), ("20-22", at("2019-12-31"), at("2022-12-31")), ("16-22", 0, at("2022-12-31")), ("23-26", at("2022-12-31"), len(idx) - 1)):
        T[f"r {n}"] = ((X[:, b].astype("float64") / X[:, a]) ** (365.25 / (idx[b] - idx[a]).days) - 1) * 100
        T[f"f {n}"] = np.concatenate([(z / np.maximum.accumulate(z, axis=1) - 1).min(axis=1) for z in np.array_split(X[:, a:b + 1], max(len(X) // 2000, 1))]) * 100
    me = pd.Series(range(len(idx)), index=idx).groupby(idx.to_period("M")).last().values
    np.save(w / "monthly.npy", np.concatenate([X[:, :1], X[:, me]], axis=1))
    np.save(w / "grid_all.npy", X)
    T.to_parquet(w / "grid.parquet")
    print(len(T) - 1, "combinations | all different:", len(T.astype(str)[KEYS].drop_duplicates()), "| months", len(me))


def rule(T, r1, r2, r, f):
    """P1's rule: ahead of D in both halves of the choosing years, worst fall at most 3 points deeper."""
    d = T.iloc[0]
    return T.index[(T[r1] > d[r1]) & (T[r2] > d[r2]) & (T[f] >= d[f] - 3)], r


def pick(w):
    T = pd.read_parquet(w / "grid.parquet")
    d = T.iloc[0]
    ok, r = rule(T, "r 16-19", "r 20-22", "r 16-22", "f 16-22")
    best = T.loc[ok].sort_values(r, ascending=False)
    C = [E.BASE] + [c for kind in ("wide", "near") for f in sorted(w.glob(f"grid_{kind}_*.json")) for c in json.load(open(f))]
    N = T[T.half == "near"]
    rows, sturdy = [], dict(E.BASE)
    for k in KEYS:
        s = pd.Series([str(C[i][k]) for i in N.index], index=N.index)
        m = pd.concat([N.groupby(s)["r 16-19"].mean(), N.groupby(s)["r 20-22"].mean(), N.groupby(s)["f 16-22"].mean(), N.groupby(s).size()], axis=1, keys=["16-19", "20-22", "fall", "n"])
        now = m.loc[str(E.BASE[k])].copy()
        m["lead 16-19"], m["lead 20-22"] = m["16-19"] - now["16-19"], m["20-22"] - now["20-22"]
        m["lead"] = (m["lead 16-19"] * 4 + m["lead 20-22"] * 3) / 7
        good = m[(m["lead 16-19"] > 0) & (m["lead 20-22"] > 0)]
        if len(good):
            v = good.lead.idxmax()
            sturdy[k] = next(x for x in E.GRID[k] if str(x) == v)
        for v, q in m.iterrows():
            rows.append({"knob": k, "value": v, "D": v == str(E.BASE[k]), **q.round(2).to_dict()})
    pd.DataFrame(rows).to_csv(OUT / "average_effect.csv", index=False)
    P = {"P1": C[best.index[0]], "P2": sturdy, "P3": [C[i] for i in best.index[:20]]}
    json.dump(P, open(OUT / "contenders.json", "w"), indent=1, default=str)
    json.dump({"P1": int(best.index[0]), "P3": [int(i) for i in best.index[:20]]}, open(w / "contenders_rows.json", "w"))
    print(f"D 2016-22: {d['r 16-22']:.1f}% / {d['f 16-22']:.1f} | {len(best)} of {len(T) - 1} qualify; share of grid ahead of D in 2016-22: {(T['r 16-22'][1:] > d['r 16-22']).mean():.0%}"
          f" (near {(N['r 16-22'] > d['r 16-22']).mean():.0%})")
    for n in ("P1", "P2"):
        print(n, {k: v for k, v in P[n].items() if v != E.BASE[k]}, {a: round(float(b), 1) for a, b in stats(E.run(P[n]), E.W["idx"]).items() if a in ("16-19", "20-22", "16-22", "fall 16-22")})
    print("P1 grid rows, next best:", best[["half", "r 16-22", "f 16-22"]].head(5).round(1).values.tolist())


def walk(w):
    """Every 1 January: P1's rule on the years so far, traded for that year."""
    T, X, idx = pd.read_parquet(w / "grid.parquet"), np.load(w / "grid_all.npy", mmap_mode="r"), E.W["idx"]
    at = lambda y: idx.searchsorted(pd.Timestamp(f"{y}-12-31"), side="right") - 1
    C = [E.BASE] + [c for kind in ("wide", "near") for f in sorted(w.glob(f"grid_{kind}_*.json")) for c in json.load(open(f))]
    rows, a19 = [], at(2018)
    Z = np.array(X, dtype="float32")
    fall = np.concatenate([z / np.maximum.accumulate(z, axis=1) - 1 for z in np.array_split(Z, max(len(Z) // 2000, 1))])
    for y in range(2019, 2027):
        e, m, z = at(y - 1), at(2015 + (y - 2015) // 2), min(at(y), len(idx) - 1)
        g1, g2, r, f = Z[:, m] / Z[:, 0], Z[:, e] / Z[:, m], Z[:, e] / Z[:, 0], fall[:, :e + 1].min(axis=1)
        ok = np.flatnonzero((g1 > g1[0]) & (g2 > g2[0]) & (f >= f[0] - .03))
        o = ok[np.argsort(-r[ok])] if len(ok) else np.array([0])            # nothing qualifies: D stays
        yr = Z[:, z] / Z[:, e] - 1
        rows.append({"year": y, "D": yr[0] * 100, "best so far": yr[o[0]] * 100, "20 best so far": yr[o[:20]].mean() * 100, "middle of the grid": np.median(yr[1:]) * 100,
                     "best pick beats % of grid": (yr[1:] < yr[o[0]]).mean() * 100, "best one with hindsight": yr.max() * 100, "qualify": len(ok),
                     "changes": ", ".join(f"{k} {C[o[0]][k]}" for k in KEYS if C[o[0]][k] != E.BASE[k])})
    R = pd.DataFrame(rows)
    R.to_csv(OUT / "walk_forward.csv", index=False)
    print(R.drop(columns="changes").round(1).to_string(index=False))
    yrs = (idx[-1] - idx[a19]).days / 365.25
    print("a year:", {k: round((np.prod(1 + R[k] / 100) ** (1 / yrs) - 1) * 100, 1) for k in ("D", "best so far", "20 best so far", "middle of the grid")})


def luck(w):
    M = np.load(w / "monthly.npy").astype("float64")
    L = np.diff(np.log(M), axis=1)                                       # monthly log returns, row 0 = D
    n, t = L.shape
    from itertools import combinations
    B = np.array_split(np.arange(t), 12)
    S = np.stack([L[:, b].sum(axis=1) for b in B])                       # block sums
    below, slope, vs = [], [], []
    tot = S.sum(axis=0)
    for c in combinations(range(12), 6):
        i = S[list(c)].sum(axis=0)
        o = tot - i
        k = i[1:].argmax() + 1
        below.append((o[1:] < o[k]).mean())
        vs.append(o[k] > o[0])
        slope.append(np.corrcoef(i[1::7], o[1::7])[0, 1])
    below = np.array(below)
    print(f"best in one half of the time, seen in the other half: below the middle of the grid {(below < .5).mean():.0%} of 924 splits; median position beats {np.median(below):.0%};"
          f" ahead of D {np.mean(vs):.0%}; correlation between halves {np.mean(slope):.2f}")
    X = L[1:] - L[0]
    mu = X.mean(axis=1)
    rng, R, bl = np.random.default_rng(5), 2000, 6
    st = rng.integers(0, t, (R, t // bl + 1))
    ix = (st[:, :, None] + np.arange(bl)).reshape(R, -1)[:, :t] % t
    W = np.zeros((R, t), dtype="float32")
    np.add.at(W, (np.arange(R)[:, None], ix), 1 / t)
    X32 = X.astype("float32")
    top = np.full(R, -np.inf)
    for a in range(0, len(X), 4000):
        top = np.maximum(top, (W @ X32[a:a + 4000].T - mu[a:a + 4000].astype("float32")).max(axis=1))
    print(f"best of {n - 1} beats D by {np.expm1(mu.max() * 12) * 100:.1f}% a year over the whole time; if none were really better the best would lead by "
          f"{np.expm1(np.median(top) * 12) * 100:.1f}% (middle case), {np.expm1(np.quantile(top, .95) * 12) * 100:.1f}% (1 in 20); chance of a lead this big by luck: {(top >= mu.max()).mean():.0%}")
    json.dump({"below_mid": float((below < .5).mean()), "median_pos": float(np.median(below)), "ahead_of_D": float(np.mean(vs)), "corr": float(np.mean(slope)), "lead": float(np.expm1(mu.max() * 12)),
               "luck_mid": float(np.expm1(np.median(top) * 12)), "luck_95": float(np.expm1(np.quantile(top, .95) * 12)), "p": float((top >= mu.max()).mean()), "n": n - 1}, open(OUT / "luck.json", "w"))


if __name__ == "__main__":
    w = Path(sys.argv[1])
    E.init(w)
    {"load": load, "pick": pick, "walk": walk, "luck": luck}[sys.argv[2]](w)
