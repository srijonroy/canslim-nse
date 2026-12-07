"""Who makes good profits? Rank named bulk/block-deal buyers, then check whether their skill lasts (user, 2026-11-17).

Data: NSE bulk/block deals 2016 - Oct 2026 (data/events/bulk, 118k rows: buyer/seller name, qty, price).
Cleaning:
  * names normalised (upper case, punctuation removed)
  * round trips dropped: a name that bought AND sold the same stock on the same day (market makers / HFT desks)
  * names where more than 30% of deal-days are round trips are dropped entirely (prop / arbitrage desks)
Events: a name's FRESH buy of a stock - net buying that day, no buy of that stock by that name in the previous 180 days.
Entry: next session's open after the deal date (the deal list is public that evening). Outcome: return after 6 and
12 months minus Nifty 500 over the same days. Only stocks with an NSE main-board price file (SME stocks have none).
Skill period 2016-2021 (12-month outcomes end by 2022); check period 2022 onwards (events with a full 12 months).
Decision bar (fixed before running): names with >= 5 fresh buys in 2016-21, ranked by median 12-month excess; the top
20% must beat the other names in 2022+ by >= 5 points of median 12-month excess AND have a higher share of buys that
beat Nifty 500. If skill does not persist, the leaderboard is mostly luck.
"""
import glob
import json
import re

import numpy as np
import pandas as pd

from canslim.exp import TUNE_OUT, Experiment, Outcome, md_table

SKILL = ("2016-01-01", "2021-12-31")
CHECK = ("2022-01-01", None)


def load_deals() -> pd.DataFrame:
    rows = []
    for f in sorted(glob.glob(str(TUNE_OUT.parent / "events" / "bulk" / "*.json"))):
        rows += json.load(open(f, encoding="utf-8"))["rows"]
    d = pd.DataFrame(rows)
    d["date"] = pd.to_datetime(d.BD_DT_DATE, format="%d-%b-%Y")
    d["who"] = d.BD_CLIENT_NAME.str.upper().str.replace(r"[^A-Z0-9 ]", " ", regex=True).str.split().str.join(" ")
    d["sym"] = d.BD_SYMBOL
    d["qty"] = pd.to_numeric(d.BD_QTY_TRD, errors="coerce")
    d["px"] = pd.to_numeric(d.BD_TP_WATP, errors="coerce")
    d["signed"] = np.where(d.BD_BUY_SELL.str.upper().str.startswith("B"), d.qty, -d.qty)
    return d.dropna(subset=["qty"])


def events(d: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    g = d.groupby(["who", "sym", "date"]).agg(buy=("signed", lambda x: x[x > 0].sum()), sell=("signed", lambda x: -x[x < 0].sum()),
                                              px=("px", "mean")).reset_index()
    g["round_trip"] = (g.buy > 0) & (g.sell > 0)
    rt = g.groupby("who").round_trip.mean()
    prop = set(rt[rt > .30].index)
    g = g[~g.who.isin(prop) & ~g.round_trip]
    b = g[g.buy > 0].sort_values("date")
    b["prev"] = b.groupby(["who", "sym"]).date.shift()
    fresh = b[b.prev.isna() | ((b.date - b.prev).dt.days > 180)].drop(columns="prev")
    return fresh, g


def outcomes(ctx, ev: pd.DataFrame) -> pd.DataFrame:
    P = ctx.lab.P
    O, C = P["open"], P["close"]
    days = C.index
    nifty = ctx.index("NIFTY 500").reindex(days).ffill()
    cols = {s: i for i, s in enumerate(C.columns)}
    Ov, Cv, nv = O.values, C.values, nifty.values
    out = []
    for r in ev.itertuples():
        j = cols.get(r.sym)
        if j is None:
            continue
        k = days.searchsorted(r.date + pd.Timedelta(days=1))
        if k >= len(days) or not Ov[k, j] == Ov[k, j]:
            continue
        e = Ov[k, j]
        row = {"who": r.who, "sym": r.sym, "date": r.date, "entry": e}
        for hz, n in (("6m", 126), ("12m", 252)):
            if k + n < len(days) and Cv[k + n, j] == Cv[k + n, j]:
                row[hz] = (Cv[k + n, j] / e - 1) - (nv[k + n] / nv[k - 1] - 1)
        out.append(row)
    return pd.DataFrame(out)


def board(E: pd.DataFrame, a, b, min_n=5) -> pd.DataFrame:
    x = E[(E.date >= a) & ((E.date <= b) if b else True)].dropna(subset=["12m"])
    t = x.groupby("who").agg(buys=("sym", "size"), stocks=("sym", "nunique"), med12=("12m", "median"),
                             mean12=("12m", "mean"), beat=("12m", lambda s: (s > 0).mean()))
    return t[t.buys >= min_n]


def run(ctx) -> Outcome:
    d = load_deals()
    fresh, clean = events(d)
    print(f"  {len(d)} deal rows, {d.who.nunique()} names; after dropping round trips / prop desks: {clean.who.nunique()} names, "
          f"{len(fresh)} fresh buys", flush=True)
    E = outcomes(ctx, fresh)
    print(f"  {len(E)} fresh buys with an NSE main-board price ({E.who.nunique()} names)", flush=True)
    S = board(E, *SKILL)
    C = board(E, CHECK[0], None, min_n=1)
    S["q"] = S.med12.rank(pct=True)
    top = set(S[S.q >= .8].index)
    rest = set(S[S.q < .8].index)
    later = E[(E.date >= CHECK[0])].dropna(subset=["12m"])
    lt, lr = later[later.who.isin(top)], later[later.who.isin(rest)]
    allm = later["12m"].median()
    res = pd.DataFrame([
        {"group": "top 20% of 2016-21 (by median 12m excess)", "names": len(top), "names active 2022+": lt.who.nunique(),
         "buys 2022+": len(lt), "median 12m excess %": round(lt["12m"].median() * 100, 1),
         "buys beating Nifty %": round((lt["12m"] > 0).mean() * 100, 1)},
        {"group": "other names with >= 5 buys in 2016-21", "names": len(rest), "names active 2022+": lr.who.nunique(),
         "buys 2022+": len(lr), "median 12m excess %": round(lr["12m"].median() * 100, 1),
         "buys beating Nifty %": round((lr["12m"] > 0).mean() * 100, 1)},
        {"group": "every named buyer 2022+", "names": later.who.nunique(), "names active 2022+": later.who.nunique(),
         "buys 2022+": len(later), "median 12m excess %": round(allm * 100, 1),
         "buys beating Nifty %": round((later["12m"] > 0).mean() * 100, 1)},
    ])
    print(res.to_string(index=False), flush=True)
    a, b_ = res.iloc[0], res.iloc[1]
    persists = (a["median 12m excess %"] >= b_["median 12m excess %"] + 5 and a["buys beating Nifty %"] > b_["buys beating Nifty %"])
    # correlation of skill-period and check-period medians for names active in both
    both = S.join(C[["med12", "buys"]], rsuffix="_later", how="inner")
    both = both[both.buys_later >= 3]
    rho = both.med12.corr(both.med12_later, method="spearman") if len(both) > 5 else np.nan
    out = TUNE_OUT / "smart-money"
    out.mkdir(parents=True, exist_ok=True)
    E.to_csv(out / "fresh_buys.csv", index=False)
    full = board(E, "2016-01-01", None, min_n=5).sort_values("med12", ascending=False)
    full.to_csv(out / "leaderboard_all_years.csv")
    S.sort_values("med12", ascending=False).to_csv(out / "leaderboard_2016_21.csv")
    both.to_csv(out / "skill_vs_later.csv")
    decision = ("skill PERSISTS: 2016-21's best buyers kept beating the rest" if persists else
                "skill does NOT persist: 2016-21's best buyers did not beat the rest by the bar afterwards")
    takeaway = (f"{E.who.nunique()} named buyers with {len(E)} fresh buys of NSE main-board stocks (2016-Oct 2026). "
                f"2022+: 2016-21's top 20% ({len(top)} names) median 12-month excess {a['median 12m excess %']}% and "
                f"{a['buys beating Nifty %']}% of buys beat Nifty 500, vs {b_['median 12m excess %']}% / "
                f"{b_['buys beating Nifty %']}% for the others; rank correlation between periods {rho:.2f} "
                f"({len(both)} names active in both). {decision}.")
    body = ("**Skill check**\n\n" + md_table(res) + "\n\n**Top 25 names, 2016-21 (median 12-month excess, >= 5 fresh buys)**\n\n"
            + md_table(S.sort_values("med12", ascending=False).head(25).round(3).reset_index())
            + "\n\nCaveats: NSE bulk/block deals only (a trade of 0.5%+ of a company's shares in a day; slow buyers never "
              "appear); BSE deals not included; SME stocks have no price file; a name can be a person, a fund or a "
              "broker account.")
    return Outcome(res, decision, takeaway, body, "Tested", tested=1)


EXPERIMENT = Experiment(
    slug="smart-money", title="Who makes good profits? Do the best bulk-deal buyers stay the best?",
    question="Among the named buyers in NSE bulk and block deals, who picked stocks that went on to beat the market - "
             "and did 2016-21's best buyers keep doing it from 2022 on, or was it luck?",
    tags="smart money, bulk deals, block deals, investors, persistence, luck", bar=None, run=run,
    method=__doc__.split("Cleaning:", 1)[1].split("Decision bar")[0].strip())
