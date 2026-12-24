"""Does the fast simulator equal canslim.gapfill.simulate day for day? usage: python -m canslim.studies.grid.parity WORKDIR PART(0|1)"""
import sys
import time

import numpy as np

from canslim.studies.gold_gaps import test as old
from canslim.studies.grid import engine as E

D = {}
JOBS = [("A our system", (0, 0, {}), dict(gap="none", idle="cash"), {}), ("B + gold", (0, 1, {}), dict(gap="none"), {}),
        ("C + gap-ups", (1, 0, {}), dict(idle="cash"), {}), ("D + both", (1, 1, {}), D, {}),
        ("D double cost", (1, 1, {"double": 1}), D, dict(cost=.006, fund_cost=.002)), ("K keeps its slot", (1, 1, {"keep": 1}), dict(gap_way="keeps"), {}),
        ("D gap-ups a day late", (1, 1, {"late": 1}), D, dict(gap_late=1)), ("D gold 8%", (1, 1, {"gold8": 1}), dict(idle="gold8"), {})]

if __name__ == "__main__":
    w, part = sys.argv[1], int(sys.argv[2])
    old.init(w + "/ref")
    E.init(w)
    for name, (g, au, opt), cfg, kw in JOBS[part::2]:
        t0 = time.time()
        _, e, _, n = old.one((name, g, au, opt))
        t1 = time.time()
        b = []
        x = E.run(cfg, book=b, **kw)
        t2 = time.time()
        y = e.values / e.values[0]
        bad = np.flatnonzero(np.abs(x / x[0] / y - 1) > 1e-6)
        s = old.stats(e)
        print(f"{name:<22} old {s['all']:.2f}% / {s['worst']:.2f}, {n} trades | biggest gap {np.abs(x / y - 1).max():.1e}, trades {len(b)}, first bad day "
              f"{E.W['dates'][bad[0]] if len(bad) else 'none'} | {t1 - t0:.1f}s vs {t2 - t1:.2f}s", flush=True)
