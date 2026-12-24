"""US companies missing from the Alpaca asset list (failed, delisted, renamed), by the ticker they had at the time.
usage: python -m canslim.studies.us.fetch_missing raw|split WORKDIR"""
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

from daytrade.sip_fetch import Client, bars

STAGE, W = sys.argv[1], sys.argv[2]
END = "2026-12-10"
cl = Client()


def get(syms, tf, n):
    """Batches of n, saved one by one, so a stopped run carries on where it was."""
    adj = ADJ
    P = Path(W, f"us_parts_{tf}_{adj}")
    P.mkdir(exist_ok=True)

    def one(k):
        q = P / f"{k:04d}.parquet"
        if not q.exists():
            bars(cl, syms[k * n:(k + 1) * n], tf, "2016-01-01", END, adj, "-").to_parquet(q)
        return pd.read_parquet(q)
    K = range((len(syms) + n - 1) // n)
    L, t0 = [], time.time()
    with ThreadPoolExecutor(12) as ex:
        for k, x in enumerate(ex.map(one, K), 1):
            L.append(x)
            if k % 25 == 0:
                print(f"{tf} {adj}: {k}/{len(K)} batches, {time.time() - t0:.0f} s", flush=True)
    return pd.concat([x for x in L if len(x)], ignore_index=True)


ADJ = STAGE                                                                                 # raw or split
S = open(f"{W}/{'us_ask' if STAGE == 'raw' else 'us_want'}.txt").read().split()
d = get(S, "1Day", 25)
d.to_parquet(f"{W}/us_extra_{ADJ}.parquet")
print(ADJ, "asked", len(S), "with bars", d.sym.nunique(), "rows", len(d), "requests", cl.n)
