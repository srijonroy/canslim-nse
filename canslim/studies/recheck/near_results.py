"""E4 (PLAN11.md): no new CAN SLIM buys when the results come within the next 5 sessions. usage: python near_results.py LIVE.pkl"""
import sys

import numpy as np
import pandas as pd

from trade import load, run, stats

D = load(sys.argv[1])
days, at = D["days"], {s: j for j, s in enumerate(D["syms"])}
F = pd.read_parquet("data/events/result_filings.parquet")
F = F[F.kind.isin(["result", "bse"]) & F.sym.isin(at)]
R = np.zeros((len(days) + 1, len(at)), bool)
R[days.searchsorted(F.eff.values), F.sym.map(at).values] = True
nxt = np.full(len(at), 10 ** 6)
wait = np.empty((len(days), len(at)), dtype="int32")                 # sessions until the next results
for i in range(len(days) - 1, -1, -1):
    wait[i] = nxt - i
    nxt = np.where(R[i], i, nxt)
out = {}
for name, k in (("our system", dict(gold=False, gaps=False)), ("picks + gap-ups + gold", {})):
    out[name] = stats(run(D, **k))
    for n in (5, 3, 10):
        out[f"  {name}, none within {n} sessions"] = stats(run(D, no_buy=lambda i, s: wait[i, s] <= n, **k))
print(pd.DataFrame(out).T.round(1).to_string())
b = []
run(D, gold=False, gaps=False, book=b)
T = pd.DataFrame(b, columns=["s", "gap", "i", "o", "e", "x", "paid", "got", "why"])
T["ret"], T["w"] = T.x / T.e - 1, [wait[i - 1, s] for i, s in zip(T.i, T.s)]
g = T.groupby(pd.cut(T.w, [0, 5, 20, 45, 10 ** 7], labels=["1-5 sessions before", "6-20", "21-45", "later / unknown"]), observed=True).ret
print((g.agg(["size", "mean", "median", "min"]).assign(won=g.apply(lambda z: (z > 0).mean())) * [1, 100, 100, 100, 100]).round(1).to_string())
