"""Riding the giant: steady climbs vs jumpy climbs. Plan written first: data/tune/giant/PLAN.md.
usage (repo root): python -m canslim.studies.giant.test PANEL_DIR    (PANEL_DIR holds panel.pkl from studies/other_system/panel.py)"""
import sys
import numpy as np, pandas as pd

D = sys.argv[1]
sys.argv = [sys.argv[0], D, "lib"]                     # sims loads the panel at import; "lib" skips its own main
from canslim.studies.other_system import sims as S   # noqa: E402

ff, u, z, days = S.ff, S.u, S.z, S.days
N, SKIP = 231, 21                                      # 12 months, last month left out

ret = ff.pct_change(fill_method=None)
ok = ret.notna()
upd = (ret > 0).astype(float).where(ok).rolling(N, min_periods=200).mean().shift(SKIP)
dnd = (ret < 0).astype(float).where(ok).rolling(N, min_periods=200).mean().shift(SKIP)
pret = ff.shift(SKIP) / ff.shift(252) - 1
ID = (np.sign(pret) * (dnd - upd)).where(u)            # lower = steadier
del upd, dnd

y = np.log(ff.where(ff > 0))
i = pd.Series(np.arange(len(days), dtype=float), index=days)
my = y.rolling(N, min_periods=N).mean()
mxy = y.mul(i, axis=0).rolling(N, min_periods=N).mean()
myy = (y * y).rolling(N, min_periods=N).mean()
mx = i - (N - 1) / 2
vx = (N * N - 1) / 12
cov = mxy.sub(my.mul(mx, axis=0))
vy = (myy - my * my).clip(lower=1e-12)
DRIFT = ((cov / vx * 252) * (cov * cov / (vx * vy))).shift(SKIP).where(u)
del y, my, mxy, myy, cov, vy

M1 = S.mom() / 2                                       # mean of the two z-scores, as in the plan
top60 = M1.rank(axis=1, ascending=False) <= 60
SC = {"G0": M1, "G1": (-ID).where(top60 & M1.notna()), "G2": DRIFT, "G3": M1 + z(-ID)}


def run(name, a, b, **k):
    return S.monthly(SC[name], a, b, **k)


def stats(e, cuts):
    return dict(cagr=S.cg(e), dd=S.dd(e), parts=[S.cg(e[p:q]) for p, q in cuts])


if __name__ == "__main__":
    A, M, Z, NEW, OLD = S.A, S.M, S.Z, S.NEW, S.OLD
    print("CHOOSE 2016 to 1 Oct 2026", flush=True)
    S.line("Nifty 500 + dividends", S.bench(M, Z), NEW)
    res = {}
    for n in SC:
        e = run(n, M, Z); res[n] = stats(e, NEW); S.line(n, e, NEW)
    g0 = res["G0"]
    ok_ = [n for n in ("G1", "G2", "G3") if res[n]["cagr"] > g0["cagr"]
           and sum(p > q for p, q in zip(res[n]["parts"], g0["parts"])) >= 2]
    print("pass the choosing rule:", ok_ or "none", flush=True)
    if not ok_:
        print("STOP: steadiness adds nothing on 2016-2026 (per plan)"); sys.exit()
    pick = max(ok_, key=lambda n: res[n]["cagr"] / -res[n]["dd"])
    print("chosen:", pick, flush=True)
    print("\nCHECK ONCE 2006-2015", flush=True)
    S.line("Nifty 500 + dividends", S.bench(A, M), OLD)
    out = {}
    for tag, k in (("", {}), (" double cost", dict(cost=.006)), (" a day late", dict(late=1))):
        for n in ("G0", pick):
            e = run(n, A, M, **k); out[n + tag] = stats(e, OLD); S.line(n + tag, e, OLD)
    verdict = all(out[pick + t]["cagr"] > out["G0" + t]["cagr"]
                  and out[pick + t]["cagr"] / -out[pick + t]["dd"] > out["G0" + t]["cagr"] / -out["G0" + t]["dd"]
                  for t in ("", " double cost", " a day late"))
    print("BAR:", "PASSED" if verdict else "FAILED", flush=True)
    print("\nafterthought, half in gold (not part of the bar)", flush=True)
    for n in ("G0", pick):
        S.line(n + " + gold, 2016-26", S.half_gold(run(n, M, Z)), NEW)
        S.line(n + " + gold, 2006-15", S.half_gold(run(n, A, M)), OLD)
