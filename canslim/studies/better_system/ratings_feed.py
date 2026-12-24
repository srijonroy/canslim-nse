"""NSE's structured credit-rating feed -> data/events/ratings/YYYY-MM.json, one request at a time, resumable. usage: python -m canslim.studies.better_system.ratings_feed"""
import json, time
import pandas as pd
from canslim import events_dl as E
KEEP = ["Symbol", "CompanyName", "ISIN", "NameOfCRAgency", "CreditRating", "RatingAction", "SpecifyOthRatingActn", "Outlook", "DateofCR", "BroadcastDateTime", "CreditRatingEarlier", "OutlookEarlier", "RatingActionEarlier", "NameOfCRAgencyEarlier", "DateOfCREarlier", "AppID"]
out = E.OUT / "ratings"; out.mkdir(parents=True, exist_ok=True); t0 = time.time(); now = pd.Timestamp.today().normalize()
for m in pd.date_range("2019-06-01", now, freq="MS"):
    f = out / f"{m:%Y-%m}.json"; end = m + pd.offsets.MonthEnd(0)
    if f.exists() and end < now: continue
    r = [{k: x.get(k) for k in KEEP} for x in E.get(f"corporate-credit-rating?index=equities&from_date={m:%d-%m-%Y}&to_date={min(end, now):%d-%m-%Y}")]
    f.write_text(json.dumps(r, ensure_ascii=False), encoding="utf-8"); print(f"{m:%Y-%m} {len(r)}", end="  ", flush=True)
print(f"\n{time.time() - t0:.0f}s")
