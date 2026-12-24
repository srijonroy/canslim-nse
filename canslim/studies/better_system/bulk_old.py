"""NSE bulk deals before 2016, newest month first -> data/events/bulk_old/YYYY-MM.json. One request at a time, resumable: a month is
written only when every weekday of it was answered. usage: python -m canslim.studies.better_system.bulk_old [FIRST_YEAR]"""
import sys, json, time
import pandas as pd
from canslim import events_dl as E
out = E.OUT / "bulk_old"; out.mkdir(parents=True, exist_ok=True); t0 = time.time(); first = sys.argv[1] if len(sys.argv) > 1 else "2006"
for m in pd.date_range(f"{first}-01-01", "2015-12-01", freq="MS")[::-1]:
    f = out / f"{m:%Y-%m}.json"
    if f.exists(): continue
    rows, full, empty = [], [], 0
    for d in pd.bdate_range(m, m + pd.offsets.MonthEnd(0)):
        day = E.get(f"historicalOR/bulk-block-short-deals?optionType=bulk_deals&from={d:%d-%m-%Y}&to={d:%d-%m-%Y}")
        rows += day; empty += not day
        if len(day) >= 70: full.append(f"{d:%Y-%m-%d}")
    f.write_text(json.dumps({"rows": rows, "truncated_days": full, "empty_weekdays": empty}, ensure_ascii=False), encoding="utf-8")
    print(f"{m:%Y-%m}: {len(rows)} deals, {empty} weekdays without any, {len(full)} days cut at 70  ({time.time() - t0:.0f}s)", flush=True)
