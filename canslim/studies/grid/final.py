"""The contenders against D on 2023-26 and under stress, and the mixes (plan: data/tune/grid/PLAN.md, steps 4 and 6).
usage: python -m canslim.studies.grid.final WORKDIR verdict | near | random | mixes MOMGOLD_PKL"""
import json
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from canslim.studies.grid import engine as E
from canslim.studies.grid.sweep import KEYS, stats

OUT = Path("data/tune/grid")
pd.set_option("display.width", 220, "display.max_columns", 30, "display.max_rows", 300)
COLS = ["all", "16-19", "20-22", "16-22", "23-26", "fall all", "fall 23-26", "sharpe"]


def contenders():
    P = json.load(open(OUT / "contenders.json"))
    return {"D": [E.BASE], "P1": [P["P1"]], "P2": [P["P2"]], "P3": P["P3"]}


def curve(cfgs, book=None, **k):
    return np.mean([E.run(c, book=book, **k) for c in cfgs], axis=0)


def best5(cfgs):
    b = []
    curve(cfgs, book=b)
    return list(pd.DataFrame(b).assign(p=lambda t: t[7] - t[6]).groupby(0).p.sum().nlargest(5).index)


def after_tax(x, idx):
    y = pd.Series(x, index=idx).groupby(idx.year).last()
    r = y / y.shift().fillna(x[0]) - 1
    bank, net = 0.0, 1.0
    for g in r:
        t = g + bank
        bank, tax = (t, 0) if t < 0 else (0.0, .2 * t)
        net *= 1 + g - tax
    return (net ** (365.25 / (idx[-1] - idx[0]).days) - 1) * 100


def verdict(w):
    idx, rows, years, curves, trades = E.W["idx"], [], {}, {}, {}
    for n, c in contenders().items():
        b = []
        x = curve(c, book=b)
        curves[n] = x
        drop = best5(c)
        tests = {"as is": {}, "double cost": dict(cost=.006, fund_cost=.002), "buys a day late": dict(late=1), "without its 5 best stocks": dict(drop=drop)}
        for t, k in tests.items():
            z = x if t == "as is" else curve(c, **k)
            rows.append({"system": n, "test": t, **{q: stats(z, idx)[q] for q in COLS}, "after tax": after_tax(z, idx)})
        g = [dict(q, idle="gold8") if q["idle"] == "gold" else q for q in c]
        rows.append({"system": n, "test": "gold only 8% a year", **{q: stats(curve(g), idx)[q] for q in COLS}})
        y = pd.Series(x, index=idx).groupby(idx.year).last()
        years[n] = ((y / y.shift().fillna(1) - 1) * 100).round(1)
        B = pd.DataFrame(b, columns=["s", "gap", "i", "j", "pin", "pout", "paid", "got", "why"])
        held = B.j.fillna(len(idx) - 1) - B.i
        r = B.got / B.paid - 1
        trades[n] = {"trades a year": len(B) / len(c) / 10.96, "won %": (r > 0).mean() * 100, "average win %": r[r > 0].mean() * 100, "average loss %": r[r <= 0].mean() * 100,
                     "sessions held (middle)": held.median(), "5 best stocks": ", ".join(E.W["syms"][s] for s in drop)}
    n5 = pd.read_parquet(w / "bench.parquet").nifty500.values
    curves["Nifty 500"] = n5 / n5[0]
    y = pd.Series(curves["Nifty 500"], index=idx).groupby(idx.year).last()
    years["Nifty 500"] = ((y / y.shift().fillna(1) - 1) * 100).round(1)
    rows.append({"system": "Nifty 500", "test": "as is", **{q: stats(curves["Nifty 500"], idx)[q] for q in COLS}})
    R = pd.DataFrame(rows).round(1)
    R.to_csv(OUT / "verdict.csv", index=False)
    pd.DataFrame(years).to_csv(OUT / "by_year.csv")
    pd.DataFrame(curves, index=idx).to_parquet(OUT / "curves.parquet")
    pd.DataFrame(trades).T.to_csv(OUT / "trades.csv")
    print(R.to_string(index=False)), print(pd.DataFrame(years).T.to_string()), print(pd.DataFrame(trades).T.to_string())
    # paired luck: how often is the contender ahead of D when the 132 months are redrawn in 6-month blocks
    L = lambda x: np.diff(np.log(np.r_[x[0], pd.Series(x, index=idx).groupby(idx.to_period("M")).last().values]))
    rng, t = np.random.default_rng(9), len(L(curves["D"]))
    ix = (rng.integers(0, t, (5000, t // 6 + 1))[:, :, None] + np.arange(6)).reshape(5000, -1)[:, :t] % t
    out = {}
    for n in ("P1", "P2", "P3"):
        d = L(curves[n]) - L(curves["D"])
        m = np.expm1(d[ix].mean(axis=1) * 12) * 100
        h = d[-48:]
        ih = (rng.integers(0, 48, (5000, 8))[:, :, None] + np.arange(6)).reshape(5000, -1) % 48
        out[n] = {"ahead of D in redrawn histories %": (m > 0).mean() * 100, "lead 5%": np.quantile(m, .05), "lead 50%": np.median(m), "lead 95%": np.quantile(m, .95),
                  "2023-26 only %": (h[ih].mean(axis=1) > 0).mean() * 100}
    print(pd.DataFrame(out).T.round(1).to_string())
    pd.DataFrame(out).T.to_csv(OUT / "lead_luck.csv")


def near(w):
    """Is each system on a plateau? Every single-knob change of it."""
    idx, rows = E.W["idx"], []
    for n, c in contenders().items():
        if n == "P3":
            continue
        for k in KEYS:
            for v in E.GRID[k]:
                if v != c[0][k]:
                    s = stats(E.run({**c[0], k: v}), idx)
                    rows.append({"system": n, "knob": k, "value": str(v), **{q: s[q] for q in COLS}})
    R = pd.DataFrame(rows)
    R.to_csv(OUT / "neighbours.csv", index=False)
    print(R.groupby("system")[["all", "16-22", "23-26", "fall all"]].describe().T.unstack().round(1).to_string() if False else
          R.groupby("system")[["all", "16-22", "23-26", "fall all"]].quantile([.1, .5, .9]).round(1).to_string())


def rand(w):
    """Do the picks matter? Random gap-ups on the same days, and random order among the stocks that pass. Also: start in another month."""
    idx, out = E.W["idx"], []
    for n, c in contenders().items():
        if n == "P3":
            continue
        a = stats(E.run(c[0]), idx)["all"]
        g = [stats(E.run(c[0], gap_seed=i), idx)["all"] for i in range(60)]
        r = [stats(E.run(c[0], seed=i), idx)["all"] for i in range(60)]
        out.append({"system": n, "a year": a, "random gap-ups, middle": np.median(g), "best": max(g), "gap-ups beat": np.mean(np.array(g) < a) * 100,
                    "random order, middle": np.median(r), "best ": max(r), "ranking beats": np.mean(np.array(r) < a) * 100})
    R = pd.DataFrame(out).round(1)
    R.to_csv(OUT / "random.csv", index=False)
    print(R.to_string(index=False))
    rows = []
    starts = [i for i in range(0, len(idx) - 750, 21)]
    S = {n: [E.run(c[0], start=i) for i in starts] for n, c in contenders().items() if n != "P3"}
    for h, lab in ((248, "1 year"), (744, "3 years")):
        for n in S:
            r = np.array([(x[h] / x[0]) ** (248 / h) - 1 for x in S[n]]) * 100
            d = np.array([(x[h] / x[0]) ** (248 / h) - 1 for x in S["D"]]) * 100
            rows.append({"system": n, "money left for": lab, "worst start": r.min(), "middle": np.median(r), "best": r.max(), "lost money %": (r < 0).mean() * 100, "ahead of D %": (r > d).mean() * 100})
    Q = pd.DataFrame(rows).round(1)
    Q.to_csv(OUT / "starts.csv", index=False)
    print(len(starts), "start dates"), print(Q.to_string(index=False))


def mixes(w):
    idx = E.W["idx"]
    m = pd.read_pickle(sys.argv[3])
    c = sqlite3.connect("data/canslim.db")
    q = pd.read_sql("SELECT date, equity FROM momgold_equity ORDER BY date", c, index_col="date", parse_dates=["date"]).equity
    j = m.index[-1] if m.index[-1] in q.index else q.index[q.index <= m.index[-1]][-1]
    m = pd.concat([m[:j], q[q.index > j] / q[j] * m[j]]).reindex(idx).ffill().bfill().values
    A = {"momentum+gold": m / m[0], "gold": np.array(E.W["fund"]["gold"][1]), "nifty": np.array(E.W["fund"]["nifty"][1])}
    month, rows = idx.to_period("M"), []
    for n, cf in contenders().items():
        X = np.stack([curve(cf)] + [v / v[0] for v in A.values()])
        r = X[:, 1:] / X[:, :-1]
        for reb in ("monthly", "yearly"):
            key = month if reb == "monthly" else idx.year
            flag = np.r_[False, np.asarray(key[1:] != key[:-1])]
            for a in range(0, 11):
                for b in range(0, 11 - a):
                    for g in range(0, 11 - a - b):
                        t = np.array([a, b, g, 10 - a - b - g]) / 10
                        if t[0] < .3:
                            continue
                        h, v = t.copy(), np.ones(len(idx))
                        for i in range(1, len(idx)):
                            h = h * r[:, i - 1]
                            s = h.sum()
                            if flag[i]:
                                s -= .003 * np.abs(h - s * t).sum()
                                h = s * t
                            v[i] = s
                        z = stats(v, idx)
                        rows.append({"system": n, "set back": reb, "own": t[0], "momentum+gold": t[1], "gold": t[2], "nifty": t[3], **{q: z[q] for q in COLS}})
        if n == "D":
            print({k: {q: round(stats(v / v[0], idx)[q], 1) for q in COLS} for k, v in A.items()})
    R = pd.DataFrame(rows)
    R.to_csv(OUT / "mixes.csv", index=False)
    d = R[(R.system == "D") & (R.own == 1)].iloc[0]
    for n in ("D", "P1", "P2", "P3"):
        x = R[(R.system == n)]
        ok = x[(x["16-22"] > d["16-22"]) & (x["16-19"] > d["16-19"]) & (x["20-22"] > d["20-22"])]
        print(n, "mixes ahead of D in both halves of 2016-22:", len(ok)), print(ok.sort_values("16-22", ascending=False).head(4).round(1).to_string(index=False))
        print("smoothest by 2016-22 return per fall:"), print(x.assign(k=x["16-22"] / -x["fall all"]).sort_values("sharpe", ascending=False).head(4).round(2).to_string(index=False))


if __name__ == "__main__":
    w = Path(sys.argv[1])
    E.init(w)
    {"verdict": verdict, "near": near, "random": rand, "mixes": mixes}[sys.argv[2]](w)
