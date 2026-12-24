"""Insider market purchases -> OUT.parquet (sym, pub). No prices are read. usage: python insiders.py OUT.parquet"""
import sys, json, glob
import pandas as pd
r = [(x["symbol"], x["date"], x["secVal"], x.get("secType") or "") for f in sorted(glob.glob("data/events/pit/*.json")) for x in json.load(open(f, encoding="utf-8"))
     if x.get("acqMode") == "Market Purchase" and x.get("personCategory") in ("Promoters", "Promoter Group", "Director", "Key Managerial Personnel")]
d = pd.DataFrame(r, columns=["sym", "pub", "v", "t"]); d["pub"] = pd.to_datetime(d["pub"], format="%d-%b-%Y %H:%M", errors="coerce"); d["v"] = pd.to_numeric(d.v, errors="coerce").fillna(0)
d = d[d["pub"].notna() & d.t.str.lower().str.contains("equity|shares")].sort_values("pub"); out = []
for s, g in d.groupby("sym"):
    big = g.set_index("pub").v.rolling("30D").sum(); last = None
    for p in big.index[big.values >= 1e7]:
        if last is None or (p - last).days > 90: out.append((s, p))
        last = p
e = pd.DataFrame(out, columns=["sym", "pub"]).sort_values("pub"); e.to_parquet(sys.argv[1]); print("insider events a year", e.groupby(e["pub"].dt.year).size().to_dict())
