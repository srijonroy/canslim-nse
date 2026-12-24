"""Independent check of the knobs the parity test does not cover: every trade of random combinations is re-derived from the raw arrays.
usage: python -m canslim.studies.grid.audit WORKDIR N SEED"""
import sys
from collections import Counter

import numpy as np

from canslim.studies.grid import engine as E

if __name__ == "__main__":
    E.init(sys.argv[1])
    rng, bad, seen = np.random.default_rng(int(sys.argv[3])), Counter(), Counter()
    O, C, V = (np.load(E.W["dir"] / f"X_{k}.npy", mmap_mode="r") for k in ("O", "C", "vol60"))
    mk, ind = np.array(E.W["mk"]), np.array(E.W["ind"])
    A = {k: np.load(E.W["dir"] / f"M_{k}.npy", mmap_mode="r") for k in ("trend", "above200", "above50", "rs_ge_0.6")}
    for _ in range(int(sys.argv[2])):
        p = {k: v[rng.integers(len(v))] for k, v in E.GRID.items()}
        if rng.random() < .5:
            p["idle"] = "cash"
        b = []
        e = E.run(p, book=b)
        ok = E.passing(*(p[k] for k in ("prox", "np_yoy", "sales", "cagr3", "roe", "rs", "npm_up", "trend", "turnover", "ext", "rank")))
        gp = E.gaps(p["gap"], p["gap_rank"])
        T, n = len(e), p["n"]
        def note(c, what):
            seen[what] += 1
            if not c:
                bad[what] += 1
        if p["idle"] == "cash":
            note(abs(1 + sum(t[7] - t[6] for t in b) - e[-1]) < 1e-9 * max(1, e[-1]), "profits add up to the final value")
        held, stuck, extra = np.zeros(T + 1, int), np.zeros(T + 1, int), np.zeros(T + 1)
        sold, active = {}, []
        for s, kind, i, j, pin, pout, paid, got, why in b:          # sales come first in the morning, so they move the size of that day's buys
            if j is not None:
                extra[j] += got - paid * .997 / pin * C[j - 1, s]
                d = j - 1
                while d > i and np.isnan(O[d, s]):
                    stuck[d] += 1
                    d -= 1
        for s, kind, i, j, pin, pout, paid, got, why in sorted(b, key=lambda t: t[2]):
            j2 = T if j is None else j
            held[i:j2] += 1
            q = i - 1
            was_ok, was_gap = s in ok[q], s in gp.get(q, [])
            note(was_ok or was_gap, "bought only on a signal of the evening before")
            note(pin == O[i, s], "bought at the open")
            if not was_gap:
                note(mk[E.BUY[p["buy_when"]]][q], "market filter for buying")
                if p["cool"] and s in sold:
                    note(q - sold[s] > p["cool"], "wait after a sale")
            if not was_ok:
                note(mk[E.BUY[p["gap_when"]]][q], "market filter for gap-ups")
                if s in sold:
                    note(q - sold[s] > 10, "gap-up wait after a sale")
            if p["size"] == "equal":
                note(paid <= (e[q] + extra[i]) / n * (1 + 1e-9), "size at most 1/n")
            else:
                note(paid <= (e[q] + extra[i]) / n * 1.5 * (1 + 1e-9), "size at most 1.5/n")
            active = [t for t in active if t[1] is None or t[1] > i] + [(s, j)]
            if p["per_ind"] < 99 and ind[s] >= 0:
                same = sum(ind[t[0]] == ind[s] for t in active)
                note(same <= p["per_ind"], "per-industry limit")
            if j is None:
                continue
            sold[s] = j
            note(pout == O[j, s], "sold at the open")
            d = j - 1
            while d > i and np.isnan(O[d, s]):                       # sale tried every day until the stock trades
                d -= 1
            days = range(max(i, d), j)                               # evenings on which the reason may have arisen
            peak = lambda x: max(pin, C[i:x + 1, s].max())
            w = {"stop": lambda x: C[x, s] <= pin * (1 - min(v for v in (p["stop"], p["gap_stop"]) if v)) * 1.0000001,
                 "trail": lambda x: peak(x) > pin and C[x, s] <= peak(x) * (1 - min(v for v in (p["trail"], p["gap_trail"]) if v)) * 1.0000001,
                 "time": lambda x: p["gap_days"] and x - i >= p["gap_days"], "made room": lambda x: p["gap_way"] == "gives" and mk[E.BUY[p["buy_when"]]][x],
                 "market": lambda x: not mk[{"correction": 1, "below200": 3}[p["sell_when"]]][x]}
            if why in w:
                note(any(w[why](x) for x in days), f"reason: {why}")
            else:
                rk = lambda x: ok[x].index(s) + 1 if s in ok[x] else 9999
                f = {"rules": lambda x: rk(x) > p["keep_rank"], "trend": lambda x: not A["trend"][x, s], "above200": lambda x: not A["above200"][x, s], "above50": lambda x: not A["above50"][x, s],
                     "rs60+200": lambda x: not (A["above200"][x, s] and A["rs_ge_0.6"][x, s])}[p["hold"]]
                note(any(x - p["confirm"] + 1 >= i and all(f(y) for y in range(x - p["confirm"] + 1, x + 1)) for x in days), f"reason: fails '{p['hold']}' {p['confirm']} days in a row")
        note((held[:T] <= n + stuck[:T]).all(), "never more than n stocks (plus any that could not be sold that day)")
    print({k: f"{v - bad[k]}/{v}" for k, v in sorted(seen.items())})
    print("PROBLEMS:", dict(bad) or "none")
