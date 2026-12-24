"""The live module (canslim/upgrades.py) on the research data: must equal jumps.py day by day. usage: python live_code.py PANELDIR EVENTDIR"""
import sys, os, glob; from pathlib import Path
sys.path.insert(0, os.getcwd()); P_, E_V = sys.argv[1], sys.argv[2]; sys.argv = [sys.argv[0], P_, E_V, "break_"]
from informed import *
from canslim import upgrades as u
x = u.filings([Path(f) for f in sorted(glob.glob("data/events/ann/*.json"))]); y = pd.read_parquet(f"{EV}/upgrades.parquet")
print("filings: live rule", len(x), "study", len(y), "same", sorted(zip(x.sym, x["pub"])) == sorted(zip(y.sym, y["pub"])), flush=True)
Cd, Od = (pd.DataFrame(v, index=days, columns=cols) for v in (C, O)); gone = {s: days[alive[j]] for s, j in ci.items() if 0 <= alive[j] < len(days) - 6}
G = pd.DataFrame({"open": W["gold"].ao.astype(float), "close": W["gold"].ac.astype(float)}).dropna(how="all")
sg = {days[i]: [cols[s] for s in sorted(np.flatnonzero(R[i]), key=lambda s: -np.nan_to_num(R6[i, s], nan=-9))] for i in np.flatnonzero(R.any(1))}
for a, b, n, pk, cuts in ((M, Z, "2016-2026", "live_2016_20.pkl", NEW), (M12, M, "2012-2015", "live_2006_20.pkl", CUT12)):
    bk = []; s_ = jumps(a, b, sig=R, gold=True, book=bk, **X); use = {d: v for d, v in sg.items() if days[a] <= d <= days[b - 1]}
    l_ = u.simulate(use, Od.iloc[a:b], Cd.iloc[a:b], G, gone=gone); e = l_["eq"].equity; done = [t for t in l_["trades"] if t["status"] == "closed"]
    print(f"{n}: largest difference from the study {np.abs(e.values / s_.values - 1).max():.1e}, closed trades {len(done)} / {len(bk)}")
    mg = pd.read_pickle(f"{P_}/{pk}").reindex(e.index); assert mg.notna().all(); h = u.halves(e, mg).sum(axis=1); line("upgrades half", e, cuts); line("momentum + gold half", mg, cuts); line("BOTH, live code", h, cuts); line("Nifty 500 + dividends", bench(a, b), cuts)
