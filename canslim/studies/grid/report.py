"""data/reports/grid_report.html from the result files of the grid study. The wording lives in data/tune/grid/words.json.
usage: python -m canslim.studies.grid.report WORKDIR"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from canslim.studies.grid import engine as E
from canslim.studies.grid.charts import CSS, JS, bars, columns, lines, scatter, table

OUT, PAGE = Path("data/tune/grid"), Path("data/reports/grid_report.html")
KNOB = {"prox": "Nearness to the 52-week high", "np_yoy": "Quarterly profit growth at least", "sales": "Sales growth at least", "cagr3": "3-year profit growth at least", "roe": "ROE at least",
        "rs": "RS at least", "npm_up": "Margin must be up", "trend": "Uptrend rule (50 > 150 > 200-day)", "turnover": "Traded value a day at least", "ext": "At most this far above the 50-day",
        "rank": "Ranked by", "n": "Number of stocks", "per_ind": "Most per industry", "hold": "A holding must keep passing", "keep_rank": "Sell below rank", "confirm": "Failing days before a sale",
        "stop": "Stop-loss", "trail": "Trailing stop", "buy_when": "Buy only when the market is", "sell_when": "Sell everything when", "cool": "Days to wait before buying back", "size": "Position size",
        "gap": "Gap-up definition", "gap_rank": "Gap-ups ranked by", "gap_stop": "Gap-up stop-loss", "gap_trail": "Gap-up trailing stop", "gap_days": "Gap-up sold after (days)", "gap_slots": "Most gap-ups at once",
        "gap_way": "Gap-up and a new CAN SLIM stock", "gap_when": "Buy gap-ups when the market is", "idle": "Spare cash in"}
WORD = {"hold": {"rules": "all the rules", "trend": "the uptrend rule only", "above200": "above the 200-day only", "above50": "above the 50-day only", "rs60+200": "RS 60 and above the 200-day"},
        "buy_when": {"always": "anything", "uptrend": "in an uptrend", "confirmed": "in a confirmed uptrend", "above200": "above its 200-day", "above50": "above its 50-day"},
        "gap_when": {"always": "anything", "uptrend": "in an uptrend"}, "sell_when": {"never": "never", "correction": "the market is in a correction", "below200": "the market is below its 200-day"},
        "rank": {"rs": "RS", "mom_12_1": "12-month return", "mom_6_1": "6-month return", "risk_adj": "return per unit of risk", "near_high": "nearness to the high", "earnings": "earnings strength",
                 "rs+earnings": "RS and earnings", "calm": "calmest first", "surprise": "profit surprise", "small": "least traded first"},
        "gap": {"none": "no gap-ups", "base": "3% open, 7% day, 3x volume", "loose": "2% / 5% / 2x", "tight": "4% / 10% / 4x", "huge volume": "5x volume", "big day": "10% day", "with growth": "profit up 25%+", "strong stock": "RS 70+"},
        "gap_way": {"gives": "gap-up makes room", "keeps": "gap-up stays"}, "idle": {"cash": "cash (0%)", "gold": "gold", "nifty": "Nifty 50 fund", "half_gold_nifty": "half gold, half Nifty"},
        "gap_rank": {"rs": "RS", "volume": "volume", "day gain": "the day's gain"}, "size": {"equal": "equal", "calmer=bigger": "calmer stocks bigger"}}
PCT = {"prox", "rs", "stop", "trail", "ext", "gap_stop", "gap_trail"}


def show(k, v):
    s = str(v)
    if k in WORD and s in WORD[k]:
        return WORD[k][s]
    if s in ("None", "nan"):
        return "no rule"
    if k in ("npm_up", "trend"):
        return "yes" if s in ("1", "1.0") else "no"
    f = float(s)
    if f == 0 and k in ("stop", "trail", "ext", "gap_trail", "gap_days", "turnover", "cool"):
        return "none"
    if k == "rs":
        return f"{f * 100:.0f}"
    if k == "prox":
        return f"within {100 - f * 100:.0f}%"
    if k in PCT:
        return f"{f * 100:.0f}%"
    if k == "turnover":
        return f"Rs {f / 1e7:.0f} crore"
    if f in (99, 999):
        return "no limit"
    return f"{f:.0f}" + ("%" if k in ("np_yoy", "sales", "cagr3", "roe") else "")


p1 = lambda v: "" if v != v else f"{v:.1f}%"


def main(w):
    T = pd.read_parquet(w / "grid.parquet")
    V, Y = pd.read_csv(OUT / "verdict.csv"), pd.read_csv(OUT / "by_year.csv", index_col=0)
    A, one = pd.read_csv(OUT / "average_effect.csv", keep_default_na=False, na_values=[""]), pd.read_csv(OUT / "one_at_a_time.csv", keep_default_na=False)
    R, L, C = pd.read_csv(OUT / "walk_forward.csv"), json.load(open(OUT / "luck.json")), pd.read_parquet(OUT / "curves.parquet")
    P, words = json.load(open(OUT / "contenders.json")), json.load(open(OUT / "words.json", encoding="utf-8"))
    NAME = {"D": "Today's best system", "P1": "Best of the grid", "P2": "Sturdy version", "P3": "20 best together", "Nifty 500": "Nifty 500"}
    h = [f"<h1>{words['title']}</h1><div class='sub'>{words['sub']}</div><div class='card verdict'>" + "".join(f"<p>{x}</p>" for x in words["verdict"]) + "</div>"]
    h.append('<div class="tiles">' + "".join(f'<div class="tile"><div class="l">{a}</div><div class="v">{b}</div><div class="d">{c}</div></div>' for a, b, c in words["tiles"]) + "</div>")

    def sec(k):
        h.append(f"<h2>{words[k][0]}</h2>" + "".join(f"<p>{x}</p>" for x in words[k][1:]))
    sec("contenders")
    v = V[V.test == "as is"].set_index("system")
    h.append(table(["", "2016-19", "2020-22", "2023-26", "All years", "Worst fall", "After tax*"], [[NAME[n]] + [p1(v.at[n, c]) for c in ("16-19", "20-22", "23-26", "all", "fall all", "after tax")] for n in v.index], bold=[0]))
    wk = C.iloc[sorted({*range(0, len(C), 5), len(C) - 1})]
    h.append(lines("What Rs 10 lakh became", "Before tax, after 0.3% cost a trade. Log scale: equal steps are equal percentage moves.", [f"{d:%Y-%m-%d}" for d in wk.index],
                   [(NAME[n], c, list((wk[n] / C[n].iloc[0] * 10).round(2))) for n, c in (("D", "s1"), ("P1", "s2"), ("P2", "s3"), ("Nifty 500", "mut"))],
                   lambda x: f"Rs {x:.0f} lakh" if x < 100 else f"Rs {x / 100:.1f} cr", [10, 20, 50, 100, 200, 400]))
    ch = [[KNOB[k], show(k, E.BASE[k]), show(k, P["P1"][k]) if P["P1"][k] != E.BASE[k] else "same", show(k, P["P2"][k]) if P["P2"][k] != E.BASE[k] else "same"] for k in KNOB if P["P1"][k] != E.BASE[k] or P["P2"][k] != E.BASE[k]]
    h.append("<details><summary>What the contenders change</summary>" + table(["Rule", "Today", "Best of the grid", "Sturdy version"], ch, text=(1, 2, 3)) + "</details>")
    sec("stress")
    tests = [t for t in V.test.unique() if t != "as is"]
    h.append(table(["All years, a year (worst fall)"] + [NAME[n] for n in ("D", "P1", "P2", "P3")],
                   [[t.capitalize()] + [f"{q['all'].iloc[0]:.1f}% ({q['fall all'].iloc[0]:.0f}%)" for n in ("D", "P1", "P2", "P3") for q in [V[(V.test == t) & (V.system == n)]]] for t in ["as is"] + tests]))
    sec("carry")
    rng = np.random.default_rng(0)
    s = T.iloc[1:].iloc[np.sort(rng.choice(len(T) - 1, 2500, replace=False))]
    h.append(scatter("Good in 2016-22, good after?", f"Each grey dot is one combination (2,500 of the {len(T) - 1:,} shown).", list(zip(s["r 16-22"].round(1), s["r 23-26"].round(1))),
                     [(v.at[n, "16-22"], v.at[n, "23-26"], NAME[n], c) for n, c in (("D", "s1"), ("P1", "s2"), ("P2", "s3"))], "2016-22", "2023-26", [("One combination", "mut"), (NAME["D"], "s1"), (NAME["P1"], "s2"), (NAME["P2"], "s3")]))
    sec("walk")
    h.append(columns("Re-choosing the best rules every January", "Return in each year. 2026 to 18 December.", [str(y) for y in R.year], [(NAME["D"], "s1", list(R["D"])), ("Best rules so far, chosen each January", "s2", list(R["best so far"]))]))
    h.append("<details><summary>Year by year, and what was chosen</summary>" + table(["Year", "Today's best", "Best so far", "20 best so far", "Middle of the grid", "Rules it changed"],
             [[r.year, p1(r.D), p1(r[2 + 1]), p1(r[4]), p1(r[5]), ", ".join(f"{(lambda q: q if q[:2] == 'RS' else q[0].lower() + q[1:])(KNOB[x.split(' ')[0]])}: {show(x.split(' ')[0], x.split(' ', 1)[1])}" for x in str(r.changes).split(", ")) if str(r.changes) not in ("", "nan") else "none: today's rules"] for r in R.itertuples()], text=(5,)) + "</details>")
    sec("knobs")
    A["value"] = A["value"].astype(str)
    q = A[A.D.astype(str) != "True"].copy()
    q["low"] = q[["lead 16-19", "lead 20-22"]].min(axis=1)
    q["high"] = q[["lead 16-19", "lead 20-22"]].max(axis=1)
    top = pd.concat([q[q.low > 0].nlargest(8, "lead"), q[q.high < 0].nsmallest(8, "lead").iloc[::-1]])
    h.append(bars("Changes that helped or hurt most, on average", f"Average change in return a year, 2016-22, over the {(T.half == 'near').sum():,} combinations close to today's rules. Only changes that point the same way in 2016-19 and 2020-22.",
                  [(f"{KNOB[r.knob]}: {show(r.knob, r.value)}", r.lead, f"2016-19: {r['lead 16-19']:+.1f} pts<br>2020-22: {r['lead 20-22']:+.1f} pts<br>2023-26: {r['lead 23-26']:+.1f} pts<br>today: {show(r.knob, E.BASE[r.knob])}") for _, r in top.iterrows()]))
    base = one.iloc[0]
    rows = [[f"{KNOB[r.knob]}: {show(r.knob, r.value)}", show(r.knob, E.BASE[r.knob])] + [p1(float(one.at[r.Index, c])) for c in ("16-19", "20-22", "23-26", "all", "fall all")] for r in one.iloc[1:].itertuples()]
    h.append("<details><summary>Every single change, one at a time (102 runs)</summary>" + table(["Change", "Today", "2016-19", "2020-22", "2023-26", "All years", "Worst fall"],
             [["Nothing changed", ""] + [p1(float(base[c])) for c in ("16-19", "20-22", "23-26", "all", "fall all")]] + rows, bold=[0], text=(1,)) + "</details>")
    sec("mixes")
    h.append(table(["Mix", "2016-19", "2020-22", "2023-26", "All years", "Worst fall"], words["mix_rows"], bold=[0]))
    sec("luck")
    sec("next")
    h.append("<details><summary>How it was done, and what it can't tell</summary>" + "".join(f"<p>{x}</p>" for x in words["method"]) + "</details>")
    PAGE.write_text(f"<!DOCTYPE html><html lang='en'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>{words['title']}</title><style>{CSS}</style><main>{''.join(h)}</main><script>{JS}</script></html>", encoding="utf-8")
    print(PAGE, PAGE.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
