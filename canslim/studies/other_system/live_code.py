"""The live module (canslim/momgold.py) run on the research data: must agree with sims.py. usage: python -m canslim.studies.other_system.live_code DIR"""
import sys, pickle
import numpy as np, pandas as pd
from canslim import momgold as m
W = pickle.load(open(sys.argv[1] + "/panel.pkl", "rb")); C, O = W["c"].astype(float), W["o"].astype(float); g = W["gold"].rename(columns={"ao": "open", "ac": "close"}).astype(float)
lastd = C.apply(lambda x: x.last_valid_index()); gone = {s: d for s, d in lastd.items() if d < C.index[-6]}
R = {d: list(m.ranking(C, W["val"], d, W["raw"], W["eq"].loc[d]).symbol) for d in m.signal_days(C.index) if C.index.get_loc(d) >= 253}
rng = np.random.default_rng(3); bad = 0
for d in rng.choice(list(R), 20, replace=False):                                      # cut the future off and rank again
    d = pd.Timestamp(d); bad += list(m.ranking(C.loc[:d], W["val"].loc[:d], d, W["raw"].loc[:d], W["eq"].loc[d]).symbol) != R[d]
print("20 past months ranked again with the future cut off:", bad, "differ", flush=True)
n5 = pd.read_parquet("data/indices/NIFTY 500.parquet").close.astype(float); out = {}
for n, a, b in (("2006-2015", "2006-01-01", "2015-12-31"), ("2016-2026", "2016-01-01", "2026-10-01"), ("2026 to 1 Oct", "2025-12-31", "2026-10-01")):
    p = {d: s for d, s in R.items() if pd.Timestamp(a) <= d <= pd.Timestamp(b)}
    if n[:6] == "2026 t": p[C.loc[a:].index[0]] = list(m.ranking(C, W["val"], C.loc[a:].index[0], W["raw"], W["eq"].loc[C.loc[a:].index[0]]).symbol); p.pop(next(d for d in sorted(p) if d.year == 2026))
    r = m.simulate(p, O.loc[a:b], C.loc[a:b], g, gone=gone); e = r["eq"].set_index("date").equity / m.CAPITAL; e.to_pickle(f"{sys.argv[1]}/live_{n[:4]}_{n[5:7]}.pkl"); y = (e.index[-1] - e.index[0]).days / 365.25
    print(f"{n}: total {100 * (e.iloc[-1] - 1):.1f}%  a year {100 * (e.iloc[-1] ** (1 / y) - 1):.1f}%  worst {100 * (e / e.cummax() - 1).min():.1f}%  cash min {r['eq'].cash[25:].min():.0f}  sum pnl ok {len(r['trades'])} trades", flush=True)
