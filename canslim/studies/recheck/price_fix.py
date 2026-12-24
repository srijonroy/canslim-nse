"""Wrong split corrections in the app's prices (found 2026-12-24), and a proposed fix. Changes nothing: reads the app's cached panels.
Fault: Fyers sometimes sends one unadjusted day, or a history adjusted twice, around a split or bonus; data.adjust only looks for falls, so it scales the
earlier prices wrongly and the stock seems to have doubled (or risen 5x, 10x) in a day. Proposed rule: a rise at the open to a whole multiple (2, 3, 4, 5, 10, 20;
within 6%) of a recent close is also a data fault; scale the earlier bars up. usage: python price_fix.py LIVE.pkl"""
import sys

import numpy as np
import pandas as pd

from trade import load

A = {k: pd.read_parquet(f"data/cache/panel_{k}.parquet") for k in ("open", "close")}
D = load(sys.argv[1])
N = pd.DataFrame(D["C"], index=D["days"], columns=D["syms"]).where(D["traded"])
C, O = A["close"], A["open"]
pc = C.ffill().shift()
last = pd.DataFrame(np.where(C.notna(), np.arange(len(C))[:, None], np.nan), C.index, C.columns).ffill().shift()
fresh = last.rsub(pd.Series(np.arange(len(C)), C.index), axis=0) <= 6      # traded in the last 6 sessions: a first day after a suspension is a real new price
up = (O / pc).where((pc >= 1) & (O / pc > 1.6) & fresh)
found, F = [], C.copy()
for (d, s), r in up.stack().items():
    k = min((2, 3, 4, 5, 10, 20), key=lambda z: abs(z / r - 1))
    if abs(k / r - 1) <= .06:
        F.loc[F.index < d, s] *= k
        found.append((s, d, k))
print("faults found", len(found))
n = 0
for s, d, k in found:
    if s not in N:
        print(f"  {s:12s} {d.date()} x{k:<3d} (no NSE price to check against)")
        continue
    x = pd.DataFrame({"app": C[s], "fixed": F[s], "nse": N[s]}).dropna()
    i = x.index.searchsorted(d)
    w = x.iloc[max(i - 5, 0):i + 5].pct_change().dropna()
    a, b = ((w[c] - w.nse).abs().max() for c in ("app", "fixed"))
    n += b < .1
    print(f"  {s:12s} {d.date()} x{k:<3d} largest daily error around it: now {a:7.1%}, after the fix {b:6.1%}")
print("right after the fix:", n, "of", len(found))
