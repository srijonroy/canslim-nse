"""Past picks: the CAN SLIM top-10 list as it would have looked every week since 2016 (user request, 2026-11-17).

Rebuilt from the backtest cache (data/cache/build.pkl): the live rules (data/tune/final.json) applied point-in-time on
each weekly date, NSE-checked result dates, ranked by RS with at most 3 per industry - the same way canslim/daily.py
builds the daily list. Caveats: only stocks listed today (delisted ones are missing); weekly, not daily, so a stock that
qualified for a few days between two weekly dates is missed; the market state is shown but does not empty the list
(the live list is also shown in a correction - the system just does not buy).

Outputs: data/history/past_picks_weekly.csv (one row per week x rank) and data/history/past_picks_summary.csv (one row
per stock). usage: python -m canslim.pastpicks
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "history"
START = "2016-01-01"


def build():
    from canslim.exp import Ctx
    ctx = Ctx()
    lab, score = ctx.lab, ctx.score.loc[START:]
    C = lab.P["close"]
    ms = lab.ms
    nifty = ctx.index("NIFTY 500")
    rows = []
    for d, r in score.iterrows():
        row = r.dropna().sort_values(ascending=False)
        per, picks = {}, []
        for s in row.index:
            g = lab.ind.get(s)
            if g and per.get(g, 0) >= 3:
                continue
            per[g] = per.get(g, 0) + 1
            picks.append(s)
            if len(picks) == 10:
                break
        for i, s in enumerate(picks, 1):
            rows.append({"week": d.date(), "rank": i, "symbol": s, "close": round(float(C.at[d, s]), 2),
                         "RS": round(float(row[s]) * 99), "industry": lab.ind.get(s), "market": ms.get(d)})
    W = pd.DataFrame(rows)
    days = C.index
    summ = []
    for s, g in W.groupby("symbol"):
        weeks = pd.to_datetime(g.week)
        first = weeks.min()
        k = days.get_indexer([first])[0]
        p0 = C.iat[k, C.columns.get_loc(s)]
        path = C[s].iloc[k:]
        wk_idx = np.sort(score.index.get_indexer(weeks))
        spells = int((np.diff(wk_idx) > 1).sum() + 1)

        def ret(n):
            return round((path.iloc[n] / p0 - 1) * 100, 1) if len(path) > n and path.iloc[n] == path.iloc[n] else None

        def vs_nifty(n):
            if len(path) <= n or not path.iloc[n] == path.iloc[n]:
                return None
            return round((path.iloc[n] / p0 - nifty.asof(path.index[n]) / nifty.asof(first)) * 100, 1)
        y = path.iloc[:253]
        now = path.dropna().iloc[-1]
        summ.append({"symbol": s, "industry": lab.ind.get(s), "first on list": first.date(),
                     "last on list": weeks.max().date(), "weeks on list": len(g), "separate spells": spells,
                     "best rank": int(g["rank"].min()), "price first listed": round(float(p0), 2),
                     "3m %": ret(63), "6m %": ret(126), "12m %": ret(252), "12m vs Nifty 500 (pts)": vs_nifty(252),
                     "best gain within 12m %": round((y.max() / p0 - 1) * 100, 1),
                     "worst drop within 12m %": round((y.min() / p0 - 1) * 100, 1),
                     "price now": round(float(now), 2), "now vs first listed (x)": round(float(now / p0), 2),
                     "on list now": weeks.max() == score.index[-1].date() if hasattr(weeks.max(), "date") else False})
    S = pd.DataFrame(summ)
    S["on list now"] = S["last on list"] == score.index[-1].date()
    S = S.sort_values("first on list")
    OUT.mkdir(parents=True, exist_ok=True)
    W.to_csv(OUT / "past_picks_weekly.csv", index=False)
    S.to_csv(OUT / "past_picks_summary.csv", index=False)
    print(f"{W.week.nunique()} weeks, {len(S)} stocks ever on the list; latest week {W.week.max()}, prices to {days[-1].date()}")
    return W, S


if __name__ == "__main__":
    build()
