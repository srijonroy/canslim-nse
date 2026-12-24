"""Less-traded companies that pass every rule today, on fresh earnings. usage: python less_today.py names LIVE.pkl PARTS.npz OUT.csv | judge OUT.csv"""
import json
import os
import sys

import numpy as np
import pandas as pd

from rebuild import earnings
from trade import load

RULES = ("profit +25%", "sales +20%", "3-year growth 15%+", "margin up")


def names(live, parts, out):
    D, P = load(live), np.load(parts)
    i = len(D["days"]) - 1
    med, base, price = P["med"][i], P["base"][i], P["price"][i]
    rs = pd.Series(np.where(base & (med >= 1e6), P["rs"][i], np.nan)).rank(pct=True).values * 99
    k = np.flatnonzero(base & price & (med >= 1e6) & (med < 3e7) & (rs >= 79.2))
    T = pd.DataFrame({"sym": [D["syms"][j] for j in k], "close": D["C"][i, k], "traded a day (lakh)": med[k] / 1e5, "rs": rs[k], "from high %": (D["C"][i, k] / np.nanmax(P["H"][i - 251:i + 1][:, k], axis=0) - 1) * 100,
                      "year %": (D["C"][i, k] / D["C"][i - 252, k] - 1) * 100})
    T.sort_values("rs", ascending=False).to_csv(out, index=False)
    print(D["days"][i].date(), len(T), "stocks:", " ".join(T.sym))


def judge(f):
    T = pd.read_csv(f)
    F = pd.read_parquet("data/events/result_filings.parquet")
    F = F[F.sym.isin(T.sym)]
    filed = {s: {k: [pd.Timestamp(t) for t in np.sort(z.ts.values)] for k, z in g.groupby("kind")} for s, g in F.groupby("sym")}
    rows = []
    for r in T.to_dict("records"):
        p = f"data/fundamentals/{r['sym']}.json"
        if not os.path.exists(p):
            rows.append({**r, "fails": "no earnings page"})
            continue
        J = json.load(open(p))
        ev, roe, ind, _ = earnings(p, filed.get(r["sym"], {}))
        last = list((J["quarters"].get("Net Profit") or {"none": 0}))[-1]
        now = [e for e in ev if e[0] <= pd.Timestamp.now()]
        if not now:
            rows.append({**r, "fails": "no quarterly figures"})
            continue
        e = max(now, key=lambda z: z[0])
        good = [v for _, v in sorted((k, v) for k, v in roe.items() if k <= pd.Timestamp.now())]
        bad = ([] if e[1] else ["growth unknown"]) + [n for n, ok in zip(RULES, e[2:]) if not ok] + ([] if good and good[-1] else ["ROE 20%"])
        rows.append({**r, "industry": ind, "last quarter": last, "fetched": J["fetched"][:10], "mcap cr": (J.get("top") or {}).get("Market Cap"), "P/E": (J.get("top") or {}).get("Stock P/E"), "fails": ", ".join(bad)})
    R = pd.DataFrame(rows)
    R.to_csv(f.replace(".csv", "_judged.csv"), index=False)
    pd.set_option("display.width", 250, "display.max_columns", 20, "display.max_colwidth", 45)
    print("last quarter in our data:", R["last quarter"].value_counts().to_dict())
    print("\nPASS EVERY RULE"); print(R[R.fails == ""].round(1).to_string(index=False))
    print("\nMISS ONE"); print(R[(R.fails != "") & ~R.fails.str.contains(",|unknown|no ", regex=True)].round(1).to_string(index=False))


if __name__ == "__main__":
    {"names": names, "judge": judge}[sys.argv[1]](*sys.argv[2:])
