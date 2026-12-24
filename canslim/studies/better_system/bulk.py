"""Bulk-deal buyers as signals. Plan: data/tune/better-system/PLAN4.md.
usage: python bulk.py events EVENTDIR            -> EVENTDIR/k1.parquet, k2.parquet, k3.parquet (no prices are read)
       python bulk.py PANELDIR EVENTDIR choose | luck K | check K FIRST_DATE"""
import sys, re, json, glob, collections
import numpy as np, pandas as pd
DROP = {"mr", "mrs", "ms", "shri", "smt", "dr", "m", "s", "the", "private", "pvt", "limited", "ltd", "llp", "huf", "and", "of", "p"}
def norm(s): return frozenset(w for w in re.sub(r"[^a-z0-9 ]", " ", (s or "").lower()).split() if w not in DROP)
IND = re.compile(r"MUTUAL FUND|\bMF\b|INSURANCE"); OUT_ = re.compile(r"ARBITRAGE|\bODI\b|SECURITIES")
INST = re.compile(IND.pattern + r"|\bLIC\b|PENSION|PROVIDENT|SOVEREIGN|GOVERNMENT|NORGES|MONETARY|ABU DHABI|UNIVERSITY|ENDOWMENT|RETIREMENT|SMALLCAP|\bFUNDS?\b|\bTRUST\b|\bSICAV\b|MAURITIUS|SINGAPORE|\bPTE\b")
NOTINS = re.compile(INST.pattern + r"|\bBANK\b|ASSET MANAGEMENT|\bAMC\b|LIFE INSURANCE|TRUSTEESHIP", re.I)
def events(out):
    INS = {"Promoters", "Promoter Group", "Promoter", "Director", "Key Managerial Personnel"}; names = collections.defaultdict(dict)
    def add(s, n, d):
        k = norm(n)
        if len(k) >= 2 and pd.notna(d): names[s][k] = min(d, names[s].get(k, d))
    for f in sorted(glob.glob("data/events/pit/*.json")):
        for x in json.load(open(f, encoding="utf-8")):
            if x.get("personCategory") in INS: add(x["symbol"], x["acqName"], pd.to_datetime(x["date"], format="%d-%b-%Y %H:%M", errors="coerce").normalize())
    who = re.compile(r"\|\s*(.+?)\s+(?:has|have) (?:submitted|informed)", re.I)
    for f in sorted(g for y in range(2012, 2016) for g in glob.glob(f"data/events/ann/{y}-*.json")):
        for x in json.load(open(f, encoding="utf-8")):
            de = x.get("desc") or ""; m = who.search(de + " | " + (x.get("attchmntText") or ""))
            if m and re.search("insider|takeover|sast", de, re.I) and "code of conduct" not in de.lower() and not NOTINS.search(m.group(1)): add(x["symbol"], m.group(1), pd.to_datetime(x["an_dt"], format="%d-%b-%Y %H:%M:%S", errors="coerce").normalize())
    r = [(x["BD_SYMBOL"], x["BD_DT_DATE"], x["BD_CLIENT_NAME"] or "", x["BD_BUY_SELL"], x["BD_QTY_TRD"] * x["BD_TP_WATP"] / 1e7) for f in sorted(glob.glob("data/events/bulk_old/*.json") + glob.glob("data/events/bulk/*.json")) for x in json.load(open(f, encoding="utf-8"))["rows"]]
    d = pd.DataFrame(r, columns=["sym", "pub", "n", "side", "v"]); d["pub"] = pd.to_datetime(d["pub"], format="%d-%b-%Y"); d["n"] = d.n.str.upper().str.replace(r"\s+", " ", regex=True).str.strip()
    g = d.pivot_table(index=["sym", "pub", "n"], columns="side", values="v", aggfunc="sum", fill_value=0).reset_index(); g = g[(g.BUY > 0) & (g.SELL < .1 * g.BUY)]
    k1 = np.array([norm(n) in names.get(s, {}) and names[s][norm(n)] <= t for s, n, t in zip(g.sym, g.n, g["pub"])]); clean = ~g.n.str.contains(OUT_); big = g.BUY >= 5
    for nm, w in (("k1", k1), ("k2", g.n.str.contains(IND) & clean & big), ("k3", g.n.str.contains(INST) & clean & big)):
        e = g[w].groupby(["sym", "pub"], as_index=False).agg(n=("n", "first"), v=("BUY", "sum")).sort_values("pub"); e = e[~(e.groupby("sym")["pub"].diff() <= pd.Timedelta(days=90))]
        e.to_parquet(f"{out}/{nm}.parquet"); print(nm, "events a year", e.groupby(e["pub"].dt.year).size().to_dict(), flush=True)
if sys.argv[1] == "events": events(sys.argv[2]); sys.exit()
jobs = sys.argv[3:]; sys.argv = [sys.argv[0], sys.argv[1], sys.argv[2], "none"]
from informed import *
def luck100(sig, a, b, tag):
    e = jumps(a, b, sig=sig, n=40, **X); g = np.array([cg(jumps(a, b, sig=sig, n=40, rng=np.random.default_rng(k), match=match, **X)) for k in range(100)])
    print(f"{tag}: {cg(e):.1f}% against random similar-sized stocks: median {np.median(g):.1f}%, range {g.min():.1f} to {g.max():.1f}, 95th {np.percentile(g, 95):.1f}; beats {(g < cg(e)).sum()} of 100", flush=True)
if jobs[0] == "choose":
    line("Nifty 500 + dividends", bench(M, Z), NEW)
    for n in ("k1", "k2", "k3"):
        bk = []; e = jumps(M, Z, sig=grid(n, 0), n=40, book=bk, **X); line(n, e, NEW); r = pd.Series([y / m - 1 for *_, m, y in bk]); print(f"      {len(bk)} closed trades, won {(r > 0).mean():.0%}, average {r.mean():.1%}, median {r.median():.1%}, in stocks {e.attrs['inv']:.0%}", flush=True)
elif jobs[0] == "luck": luck100(grid(jobs[1], 0), M, Z, jobs[1] + " 2016-2026")
elif jobs[0] == "check":
    a = days.searchsorted(pd.Timestamp(jobs[2])); S = grid(jobs[1], 0); y0 = days[a].year; cuts = ((str(y0), "2013"), ("2014", "2015")) if y0 >= 2012 else ((str(y0), "2008"), ("2009", "2011"), ("2012", "2015"))
    line("Nifty 500 + dividends", bench(a, M), cuts); line(jobs[1], jumps(a, M, sig=S, n=40, **X), cuts); line(jobs[1] + " a day late", jumps(a, M, sig=S, n=40, late=1, **X), cuts); luck100(S, a, M, f"{jobs[1]} {days[a].date()} to 2015")
