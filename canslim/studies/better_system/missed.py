"""The upgrades hidden in PDFs. Plan: data/tune/better-system/PLAN6.md.
usage: python missed.py PANELDIR EVENTDIR harness | n1 | luck FROM TO OUT.npy | n2"""
import sys; jobs = sys.argv[3:]; sys.argv = [sys.argv[0], sys.argv[1], sys.argv[2], "none"]
from informed import *
CUTN = (("2018", "2019"), ("2020", "2022"), ("2023", "2026"))
def put(d):
    k = d.sym.map(Q.SYM); p = days.searchsorted(d["pub"].dt.normalize()); ok = k.notna().values & (p < len(days)); G = np.zeros(C.shape, bool); G[p[ok], k[ok].map(ci).values] = True; return G & U7
def first(d, quiet=180): d = d.sort_values("pub"); return d[~(d.groupby("sym")["pub"].diff() <= pd.Timedelta(days=quiet))]
KN = pd.read_parquet(f"{EV}/upgrades.parquet")[["sym", "pub"]]; KN = KN[KN["pub"] >= "2015-06-01"]
def new_events():
    d = pd.read_parquet("data/events/rating_read.parquet"); d = d[d.up].rename(columns={"symbol": "sym"})[["sym", "pub"]]; d["sym"] = d.sym.str.strip(); d = first(d); z = pd.merge_asof(d.sort_values("pub"), first(KN).sort_values("pub").rename(columns={"pub": "had"}), left_on="pub", right_on="had", by="sym")
    return z[~((z["pub"] - z.had) <= pd.Timedelta(days=180))][["sym", "pub"]]
def both():
    d = pd.read_parquet("data/events/rating_read.parquet"); d = d[d.up].rename(columns={"symbol": "sym"})[["sym", "pub"]]; d["sym"] = d.sym.str.strip(); return first(pd.concat([d, KN]))
def stats(tag, sig, a=M, **k):
    bk = []; e = jumps(a, Z, sig=sig, book=bk, **{**X, **k}); line(tag, e, NEW); r = pd.Series([y / m - 1 for *_, m, y in bk]); print(f"      {len(bk)} closed trades, won {(r > 0).mean():.0%}, average {r.mean():.1%}, median {r.median():.1%}, in stocks {e.attrs['inv']:.0%}", flush=True); return e, bk
if jobs[0] == "harness": line("Nifty 500 + dividends", bench(M, Z), NEW); stats("R1 as before", R)
elif jobs[0] == "n1":
    d = new_events(); S = put(d); a = int(np.flatnonzero(S.any(axis=1))[0]); print("from", days[a].date(), "|","new events", len(d), "in the universe", int(S.sum()), "by year", {int(y): int(S[days.year == y].sum()) for y in range(2016, 2027)}); line("Nifty 500 + dividends", bench(a, Z), CUTN); e, bk = stats("N1 new events", S, a)
    B = pd.DataFrame(bk, columns=["s", "i", "j", "m", "y"]); t = list(B.assign(r=B.y / B.m).groupby("s").r.max().nlargest(10).index)
    for nm, k in {"without its 5 best": dict(drop=t[:5]), "without its 10 best": dict(drop=t), "double cost": dict(cost=.006), "a day late": dict(late=1), "40 slots": dict(n=40), "idle money in gold": dict(gold=True)}.items(): line("   " + nm, jumps(a, Z, sig=S, **{**X, **k}), CUTN)
elif jobs[0] == "luck":
    S = put(new_events()); a = int(np.flatnonzero(S.any(axis=1))[0]); np.save(jobs[3], np.array([cg(jumps(a, Z, sig=S, rng=np.random.default_rng(k), match=match, **X)) for k in range(int(jobs[1]), int(jobs[2]))]))
elif jobs[0] == "n2":
    A = put(both()); m4 = cand("M4", M, Z); line("Nifty 500 + dividends", bench(M, Z), NEW); line("momentum + gold", m4, NEW); line("R4 as before", mix([jumps(M, Z, sig=R, gold=True, **X), m4]), NEW); stats("all upgrades alone", A)
    line("all upgrades, idle money in gold", jumps(M, Z, sig=A, gold=True, **X), NEW); line("N2 half that, half momentum + gold", mix([jumps(M, Z, sig=A, gold=True, **X), m4]), NEW)
    line("   double cost", mix([jumps(M, Z, sig=A, gold=True, **{**X, "cost": .006}), cand("M4", M, Z, cost=.006)]), NEW); line("   a day late", mix([jumps(M, Z, sig=A, gold=True, late=1, **X), cand("M4", M, Z, late=1)]), NEW)
