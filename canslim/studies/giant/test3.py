"""Better momentum, round 3: momentum inside strong sectors. Plan: data/tune/giant/PLAN3.md.
usage (repo root): python -m canslim.studies.giant.test3 PANEL_DIR"""
import sys, json, glob, os
import numpy as np, pandas as pd

D = sys.argv[1]
sys.argv = [sys.argv[0], D, "lib"]
from canslim.studies.other_system import sims as S   # noqa: E402

ff, z, days = S.ff, S.z, S.days
lab = {}
for f in glob.glob("data/fundamentals/*.json"):
    try:
        p = json.load(open(f, encoding="utf-8")).get("industry") or []
    except Exception:
        continue
    if p:
        lab[os.path.basename(f)[:-5]] = p[0]
cols = ff.columns
has = pd.Series([c in lab for c in cols], index=cols)
uL = S.u & has.values                                  # labelled pool
S.u = uL                                               # mom() reads S.u: G0 on the labelled pool
G0L = S.mom() / 2
r121 = (ff.shift(21) / ff.shift(252) - 1).where(uL)
grp = pd.Series({c: lab.get(c) for c in cols})
gnames = sorted(set(lab[c] for c in cols if c in lab))
ends = set(S.lastday)
GS = pd.DataFrame(np.nan, index=days, columns=cols)    # each stock's group strength, month ends only
TOP = pd.DataFrame(False, index=days, columns=cols)
for i in sorted(ends):
    row = r121.iloc[i]
    g = row.groupby(grp).agg(["mean", "count"])
    g = g[g["count"] >= 3]["mean"]
    if len(g) < 3:
        continue
    cut = g.quantile(2 / 3)
    m = grp.map(g)
    GS.iloc[i] = m.values
    TOP.iloc[i] = (m >= cut).fillna(False).values
zg = z(GS).fillna(0)
SC = {"G0L": G0L, "S1": G0L.where(TOP), "S2": G0L + zg.where(G0L.notna())}


def run(n, a, b, **k):
    return S.monthly(SC[n], a, b, **k)


def st(e):
    return S.cg(e), S.dd(e), S.cg(e) / -S.dd(e)


if __name__ == "__main__":
    A, M, Z, NEW, OLD = S.A, S.M, S.Z, S.NEW, S.OLD
    print("groups with >= 3 members, median per month end:",
          int(np.median([GS.iloc[i].dropna().nunique() for i in sorted(ends) if GS.iloc[i].notna().any()])), flush=True)
    print("CHOOSE 2016 to 1 Oct 2026", flush=True)
    S.line("Nifty 500 + dividends", S.bench(M, Z), NEW)
    res, eq = {}, {}
    for n in SC:
        eq[n] = run(n, M, Z); res[n] = st(eq[n]); S.line(n, eq[n], NEW)
    g = res["G0L"]
    ok = [n for n in ("S1", "S2") if res[n][2] > g[2] and res[n][0] >= g[0] - 2]
    print("qualify:", ok or "none", flush=True)
    if ok:
        pick = max(ok, key=lambda n: res[n][2]); print("chosen:", pick, flush=True)
        print("\nCHECK ONCE 2006-2015 (labelled stocks only: flatters both)", flush=True)
        b5 = S.bench(A, M); S.line("Nifty 500 + dividends", b5, OLD); nb = S.cg(b5)
        out = {}
        for tag, k in (("", {}), (" double cost", dict(cost=.006)), (" a day late", dict(late=1))):
            for n in ("G0L", pick):
                e = run(n, A, M, **k); out[n + tag] = st(e); S.line(n + tag, e, OLD)
        verdict = all(out[pick + t][2] > out["G0L" + t][2] and out[pick + t][0] >= nb for t in ("", " double cost", " a day late"))
        print("BAR:", "PASSED" if verdict else "FAILED", flush=True)
    print("\nafterthought: half in gold, 2016-26", flush=True)
    for n in SC:
        S.line(n + " + half gold", S.half_gold(eq[n]), NEW)
