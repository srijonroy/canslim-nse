"""Links to the PDFs of NSE credit-rating notices -> data/events/rating_links/YYYY-MM.json, one request at a time, resumable. No prices.
usage: python -m canslim.studies.better_system.rating_links [FIRST_YEAR]"""
import sys, re, json, time
import pandas as pd
from canslim import events_dl as E
RATING = re.compile(r"credit rating|rating (?:action|revision|upgrade|rationale)|revision in rating|\b(?:crisil|icra|care ratings|india ratings|ind-ra|brickwork|acuit|infomerics)\b", re.I)
out = E.OUT / "rating_links"; out.mkdir(parents=True, exist_ok=True); t0 = time.time(); now = pd.Timestamp.today().normalize(); n = 0
for m in pd.date_range(f"{sys.argv[1] if len(sys.argv) > 1 else 2016}-01-01", now, freq="MS")[::-1]:
    f = out / f"{m:%Y-%m}.json"; end = m + pd.offsets.MonthEnd(0)
    if f.exists() and end < now: continue
    a = E.get(f"corporate-announcements?index=equities&from_date={m:%d-%m-%Y}&to_date={min(end, now):%d-%m-%Y}")
    r = [{k: x.get(k) for k in ("symbol", "an_dt", "desc", "attchmntText", "attchmntFile", "seq_id", "fileSize")} for x in a if RATING.search((x.get("desc") or "") + " | " + (x.get("attchmntText") or "")) and x.get("symbol") not in ("CARERATING", "ICRA", "CRISIL")]
    f.write_text(json.dumps(r, ensure_ascii=False), encoding="utf-8"); n += len(r); print(f"{m:%Y-%m} {len(r)}/{len(a)}", end="  ", flush=True)
print(f"\n{n} rating notices, {time.time() - t0:.0f}s")
