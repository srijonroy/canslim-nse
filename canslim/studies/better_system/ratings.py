"""Rating upgrades from NSE announcements -> OUT.parquet (sym, pub, narrow, txt). No prices are read. usage: python ratings.py OUT.parquet"""
import sys, re, json, glob
from concurrent.futures import ProcessPoolExecutor
import pandas as pd
AG = re.compile(r"crisil|icra|\bcare\b|care ratings|india ratings|ind-ra|fitch|brickwork|\bbwr\b|acuit|smera|infomerics|moody|credit rating")
def one(f):
    out = []
    for x in json.load(open(f, encoding="utf-8")):
        cat = (x.get("desc") or "").strip().lower(); txt = ((x.get("desc") or "") + " | " + (x.get("attchmntText") or "")).lower()
        if "upgrad" not in txt or not x.get("symbol"): continue
        narrow = "credit rating" in cat                                            # the rule of canslim/eventtests.py, unchanged
        if narrow or ("rating" in txt and AG.search(txt)): out.append((x["symbol"].strip(), x["an_dt"], narrow, txt[:500]))
    return out
if __name__ == "__main__":
    with ProcessPoolExecutor(6) as ex: r = [y for z in ex.map(one, sorted(glob.glob("data/events/ann/*.json")), chunksize=4) for y in z]
    d = pd.DataFrame(r, columns=["sym", "pub", "narrow", "txt"]); d["pub"] = pd.to_datetime(d["pub"], format="%d-%b-%Y %H:%M:%S", errors="coerce"); d = d.dropna(subset=["pub"]).sort_values("pub"); d.to_parquet(sys.argv[1])
    def starts(x): return x[~(x.groupby("sym")["pub"].diff() <= pd.Timedelta(days=180))]
    print(pd.DataFrame({"narrow filings": d[d.narrow].groupby(d["pub"].dt.year).size(), "narrow events": starts(d[d.narrow]).groupby(d["pub"].dt.year).size(), "wide filings": d.groupby(d["pub"].dt.year).size(), "wide events": starts(d).groupby(d["pub"].dt.year).size()}).fillna(0).astype(int).T.to_string())
    w = d[~d.narrow]; print("wide-only samples, 2012-2015 and later:")
    for t in pd.concat([w[w["pub"] < "2016"].sample(14, random_state=1), w[w["pub"] >= "2016"].sample(8, random_state=1)]).itertuples(): print("  ", t.pub.date(), t.sym, "|", re.sub(r"\s+", " ", t.txt)[:230].encode("ascii", "replace").decode())
