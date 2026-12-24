"""Our picks + gold over 2016-2026 with the live portfolio's own simulate(). usage: PYTHONPATH=. python own_gold_live.py RULESDIR PANELDIR"""
import sys, pickle
import numpy as np, pandas as pd
SP, PD = sys.argv[1:3]; sys.argv = [sys.argv[0], SP]
exec(open("canslim/studies/backtest_check/fixed.py", encoding="utf-8").read().split("\na=list(days)")[0])
from canslim import cashfund as cf
from canslim.experiments.exact_list import fills
from canslim.momgold import GOLD_FILE
from canslim.pickgold import gold_bars
D = pickle.load(open(SP + "/d18/full.pkl", "rb")); px = fills(D["P"]); ms = {f"{d:%Y-%m-%d}": s for d, s in D["ms"].items()}; ind = lambda s, d: D["ind"].get(s)
g0 = pickle.load(open(PD + "/panel.pkl", "rb"))["gold"][["ao", "ac"]].astype(float); g1 = gold_bars(pd.read_parquet(GOLD_FILE)); cut = g0.ac.last_valid_index(); k = g0.ac[cut] / g1.close[cut]
b = pd.DataFrame({"fill": g0.ao.where(g0.ao > 0).fillna(g0.ac.shift()), "close": g0.ac}).dropna()[:cut]; b = pd.concat([b, (g1 * k)[g1.index > cut]])["2015-06-01":]
cg = lambda z: ((z.iloc[-1] / z.iloc[0]) ** (365.25 / (z.index[-1] - z.index[0]).days) - 1) * 100; dd = lambda z: (z / z.cummax() - 1).min() * 100
for tag, m in (("as now", P["AS THE APP RUNS NOW"]), ("bug fixed", P["BOTH FIXED (unknown = fail)"])):
    sc = S(m); passing = {f"{d:%Y-%m-%d}": [cols[j] for j in np.argsort(-np.nan_to_num(sc[i], nan=-1), kind="stable")[:int(np.isfinite(sc[i]).sum())]] for i, d in enumerate(days)}
    for nm, f in (("idle cash 0%", None), ("idle cash in gold", cf.Fund(b))):
        r = cf.simulate(passing, ms, ind, *px, fund=f); e = pd.Series({pd.Timestamp(x["date"]): x["equity"] for x in r["eq"]})
        print(f"LIVE CODE {tag:10s} {nm:18s} to 1 Oct 2026 {cg(e[:'2026-10-01']):5.1f}% a year, worst {dd(e[:'2026-10-01']):6.1f} | to {days[-1].date()} {cg(e):5.1f}%, worst {dd(e):6.1f} | stocks traded {len(r['trades'])}, gold trades a year {len(r['moves']) / 10.96:.0f}", flush=True)
