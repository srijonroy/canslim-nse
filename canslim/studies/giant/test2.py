"""Better momentum, round 2: residual momentum, acceleration, 52-week high, crash brake. Plan: data/tune/giant/PLAN2.md.
usage (repo root): python -m canslim.studies.giant.test2 PANEL_DIR"""
import sys
import numpy as np, pandas as pd

D = sys.argv[1]
sys.argv = [sys.argv[0], D, "lib"]
from canslim.studies.other_system import sims as S   # noqa: E402

ff, u, z, days = S.ff, S.u, S.z, S.days
N, SKIP = 231, 21
M1 = S.mom() / 2
top60 = (M1.rank(axis=1, ascending=False) <= 60) & M1.notna()

# R1 residual momentum
ret = ff.pct_change(fill_method=None)
m = S.n5.pct_change(fill_method=None)
has = ret.notna()
mm = has.mul(m, axis=0).where(has)
roll = lambda x: x.rolling(504, min_periods=400).mean()
Er, Em = roll(ret), roll(mm)
beta = (roll(ret.mul(m, axis=0)) - Er * Em) / (roll(mm * mm) - Em * Em)
del Er, Em, mm
res = ret - beta.shift(1).mul(m, axis=0)
del beta
R1 = (res.rolling(N, min_periods=200).sum() / res.rolling(N, min_periods=200).std()).shift(SKIP).where(u)
del res

# A1 acceleration: c of log price = a + b t + c t^2, full 231-day windows
y = np.log(ff.where(ff > 0))
j = pd.Series(np.arange(len(days), dtype=float), index=days)
S0 = y.rolling(N, min_periods=N).sum()
S1 = y.mul(j, axis=0).rolling(N, min_periods=N).sum()
S2 = y.mul(j * j, axis=0).rolling(N, min_periods=N).sum()
cen = j - (N - 1) / 2
x = np.arange(N) - (N - 1) / 2
v = (x * x).mean()
p2 = (x * x - v)
syx2 = S2 - S1.mul(2 * cen, axis=0) + S0.mul(cen * cen, axis=0)
curv = (syx2 - v * S0) / (p2 * p2).sum()
A1 = curv.shift(SKIP).where(top60)
del y, S0, S1, S2, syx2, curv

# H1 52-week high
H1 = (ff / ff.rolling(252, min_periods=235).max()).where(u) + 1e-6 * M1.fillna(0)

SC = {"G0": M1, "R1": R1, "A1": A1, "H1": H1}


def brake(e, cost=.003, late=0):
    """V1: share in G0 = min(1, typical / recent volatility), set at month ends; rest cash at 0%."""
    r = e.pct_change().fillna(0)
    sd = r.rolling(126, min_periods=100).std()
    ends = [k for k in range(len(e) - 1) if e.index[k].month != e.index[k + 1].month]
    w, seen, wt = pd.Series(np.nan, index=e.index), [], {}
    for k in ends:
        rec = sd.iloc[k]
        wt[k] = 1.0 if (len(seen) < 12 or not np.isfinite(rec)) else min(1.0, np.median(seen) / rec)
        if np.isfinite(rec):
            seen.append(rec)
    a, b, cur, out, sched = 1.0, 0.0, 1.0, [], {k + 1 + late: wt[k] for k in wt}
    rv = r.values
    for t in range(len(e)):
        a *= 1 + rv[t] if t else 1
        if t in sched:
            tot = a + b; na = sched[t] * tot; c = abs(na - a) * cost; a, b = na, tot - na - c
        out.append(a + b)
    return pd.Series(out, index=e.index)


def run(name, a, b, **k):
    if name == "V1":
        kb = {x: y for x, y in k.items()}
        e = S.monthly(M1, a, b, **kb)
        return brake(e, cost=k.get("cost", .003), late=k.get("late", 0))
    return S.monthly(SC[name], a, b, **k)


def st(e):
    return S.cg(e), S.dd(e), S.cg(e) / -S.dd(e)


if __name__ == "__main__":
    A, M, Z, NEW, OLD = S.A, S.M, S.Z, S.NEW, S.OLD
    print("CHOOSE 2016 to 1 Oct 2026", flush=True)
    S.line("Nifty 500 + dividends", S.bench(M, Z), NEW)
    res, eq = {}, {}
    for n in ("G0", "R1", "A1", "H1", "V1"):
        eq[n] = run(n, M, Z); res[n] = st(eq[n]); S.line(n, eq[n], NEW)
    g = res["G0"]
    ok = [n for n in ("R1", "A1", "H1", "V1") if res[n][2] > g[2] and res[n][0] >= g[0] - 2]
    print("qualify:", ok or "none", flush=True)
    if ok:
        pick = max(ok, key=lambda n: res[n][2]); print("chosen:", pick, flush=True)
        print("\nCHECK ONCE 2006-2015", flush=True)
        b5 = S.bench(A, M); S.line("Nifty 500 + dividends", b5, OLD); nb = S.cg(b5)
        out = {}
        for tag, k in (("", {}), (" double cost", dict(cost=.006)), (" a day late", dict(late=1))):
            for n in ("G0", pick):
                e = run(n, A, M, **k); out[n + tag] = st(e); S.line(n + tag, e, OLD)
        verdict = all(out[pick + t][2] > out["G0" + t][2] and out[pick + t][0] >= nb for t in ("", " double cost", " a day late"))
        print("BAR:", "PASSED" if verdict else "FAILED", flush=True)
    print("\nafterthoughts (not part of the bar)", flush=True)
    for n in ("R1", "A1", "H1"):
        S.line(n + " + brake, 2016-26", brake(eq[n]), NEW)
    for n in ("G0", "R1", "A1", "H1", "V1"):
        S.line(n + " + half gold, 2016-26", S.half_gold(eq[n]), NEW)
