"""Early-signal tournament: which signal spots future CAN SLIM leaders BEFORE the system can buy them? (2026-11-17)

The system buys late (RS >= 80, within 15% of the high: median 2.45x off the 1-year low). Earlier entries tried so
far caught more big winners but doubled the drawdown. Step 1 here: score several early signals on the same yardstick,
counting only stocks NOT on the CAN SLIM list that day (the point is to be early). Step 2 (a later test) would be a
starter position (1/3 slot, 8% stop) topped up when the stock joins the list.

Signals (signal at a day's close, measured from the next open; liquid universe; not on the CAN SLIM list):
  EP              earnings gap-up ("episodic pivot"): on the result day or the session after (NSE-checked result
                  dates), the stock opens 3%+ above the previous close, closes 7%+ up, on volume >= 3x its 50-day avg
  EP after quiet  the same, after a quiet stretch: the 60 sessions before had a high-to-low range of <= 35%
  RS line leads   price / Nifty 500 makes a new 52-week high while the price is still 5%+ below its own 52-week high
                  (first in 20 sessions)
  Contraction     10-day average daily range <= half the 100-day average, trend template, within 15% of the high
                  (first in 20 sessions) - a continuous version of the contraction the user sees on charts
  Promoter buy    first promoter / promoter-group open-market purchase after 90 days without one (SEBI PIT, 2016+)
Baseline: a 3% random sample of liquid stock-days not on the list.
Yardstick: median return 6 months later minus Nifty 500; % doubling within 12 months; % hitting -8% before +20%;
% joining the CAN SLIM list within 63 sessions.
Decision bar (fixed before running), in BOTH 2016-19 and 2020-22: median 6-month excess >= baseline + 3 points,
doubling rate >= 1.3x baseline, and joining the list >= 1.5x baseline. Five signals are tested at once, so one could
pass by luck; 2023+ is shown, never used.
"""
import numpy as np
import pandas as pd

from canslim import tune
from canslim.exp import TUNE_OUT, Experiment, Outcome, md_table
from canslim.experiments import vcp


def first_in(m: pd.DataFrame, n=20) -> pd.DataFrame:
    prev = m.shift(1).rolling(n, min_periods=1).max().fillna(0).astype(bool)
    return m & ~prev


def signals(ctx):
    lab = ctx.lab
    P, U, S = lab.P, lab.U, lab.S
    o, h, lo, c, v = P["open"], P["high"], P["low"], P["close"], P["volume"]
    liquid = vcp.daily(U.astype(float), c).fillna(0).astype(bool)          # weekly panels -> daily
    v50 = v.rolling(50, min_periods=40).mean().shift(1)
    pc = c.shift(1)
    big_day = (o >= 1.03 * pc) & (c >= 1.07 * pc) & (v >= 3 * v50)
    # result windows: the session on/after the NSE-checked known date and the one after it
    win = pd.DataFrame(False, index=c.index, columns=c.columns)
    idx = c.index
    for sym, f in lab.fund.items():
        if sym not in win.columns:
            continue
        kd = pd.to_datetime(f["q"]["known"]).dropna()
        pos = idx.searchsorted(kd.values)
        j = win.columns.get_loc(sym)
        for p_ in pos:
            for q_ in (p_, p_ + 1):
                if q_ < len(idx):
                    win.iat[q_, j] = True
    ep = big_day & win & liquid
    rng60 = h.shift(1).rolling(60, min_periods=50).max() / lo.shift(1).rolling(60, min_periods=50).min() - 1
    nifty = ctx.index("NIFTY 500").reindex(idx).ffill()
    rs = c.div(nifty, axis=0)
    rs_lead = (rs >= rs.rolling(252, min_periods=200).max()) & (c <= .95 * h.rolling(252, min_periods=200).max())
    dr = (h - lo) / c
    contr = (dr.rolling(10, min_periods=8).mean() <= .5 * dr.rolling(100, min_periods=80).mean()) & \
            (vcp.daily(S["trend"], c) == 1) & (vcp.daily(S["prox_high"], c) >= .85)
    from canslim.eventtests import load_pit, first_in_window
    d = load_pit()
    b = first_in_window(d[d.promoter & d.acqMode.eq("Market Purchase")])
    pb = pd.DataFrame(False, index=idx, columns=c.columns)
    for r in b.itertuples():
        if r.sym in pb.columns:
            k = idx.searchsorted(r.date)
            if k < len(idx):
                pb.iat[k, pb.columns.get_loc(r.sym)] = True
    on_list = vcp.daily(ctx.score.notna().astype(float), c).fillna(0).astype(bool)
    off = liquid & ~on_list
    rnd = pd.DataFrame(np.random.default_rng(11).random(c.shape) < .03, index=idx, columns=c.columns)
    return {
        "baseline (3% random sample)": off & rnd,
        "EP earnings gap-up": ep & ~on_list,
        "EP after a quiet stretch": ep & (rng60 <= .35) & ~on_list,
        "RS line leads price": first_in(rs_lead & liquid) & ~on_list,
        "Contraction near the high": first_in(contr & liquid) & ~on_list,
        "Promoter market buy": pb & off,
    }, on_list


def run(ctx) -> Outcome:
    sig, on_list = signals(ctx)
    L = on_list.values.astype(float)
    # joins[t] = on the list at any of the next 63 sessions
    J = pd.DataFrame(L[::-1], index=on_list.index[::-1]).rolling(63, min_periods=1).max().values[::-1]
    J = np.vstack([J[1:], np.zeros((1, J.shape[1]))])
    nifty = ctx.index("NIFTY 500")
    halves = {**tune.HALVES, "2023+": ("2023-01-01", None)}
    rows = []
    for name, m in sig.items():
        for hn, (a, b) in halves.items():
            df = vcp.outcomes(ctx.lab, m, nifty, a, b, extra={"joins": J})
            r = vcp.summarize(name, df, hn)
            if len(df):
                r["joins list in 3m %"] = round(df.joins.mean() * 100, 1)
            rows.append(r)
            print(f"  {hn:<6} {name:<30} n {r['events']:>6}  6m {r.get('median 6m excess %')}  2x {r.get('doubled in 12m %')}"
                  f"  stop-first {r.get('-8% before +20% %')}  joins {r.get('joins list in 3m %')}", flush=True)
    E = pd.DataFrame(rows)
    ix = E.set_index(["group", "period"])
    base = "baseline (3% random sample)"

    def ok(g, h):
        x, bb = ix.loc[(g, h)], ix.loc[(base, h)]
        return (x["median 6m excess %"] >= bb["median 6m excess %"] + 3 and x["doubled in 12m %"] >= 1.3 * bb["doubled in 12m %"]
                and x["joins list in 3m %"] >= 1.5 * bb["joins list in 3m %"])
    names = [n for n in sig if n != base]
    passed = [g for g in names if all(ok(g, h) for h in tune.HALVES)]
    E["passes bar"] = [r.period in tune.HALVES and r.group in passed for r in E.itertuples()]
    out = TUNE_OUT / "early-signals"
    out.mkdir(parents=True, exist_ok=True)
    E.to_csv(out / "results.csv", index=False)
    decision = (", ".join(passed) + " pass the bar - next: starter-position test") if passed else "no early signal passes the bar"

    def line(g):
        return (f"{g}: 6m {ix.at[(g, '16-19'), 'median 6m excess %']}/{ix.at[(g, '20-22'), 'median 6m excess %']}%, "
                f"doubled {ix.at[(g, '16-19'), 'doubled in 12m %']}/{ix.at[(g, '20-22'), 'doubled in 12m %']}%, "
                f"joins {ix.at[(g, '16-19'), 'joins list in 3m %']}/{ix.at[(g, '20-22'), 'joins list in 3m %']}%")
    takeaway = ("2016-19 / 2020-22, signals vs a random liquid stock not on the list. " + "; ".join(line(g) for g in [base] + names)
                + f". {decision}.")
    return Outcome(E, decision, takeaway, md_table(E), "Passed the bar - needs a decision" if passed else "Tested, not adopted",
                   tested=len(names))


EXPERIMENT = Experiment(
    slug="early-signals", title="Early-signal tournament: spotting future leaders before CAN SLIM can buy them",
    question="The system buys after a big move. Which signal - an earnings gap-up, the RS line leading price, a "
             "volatility contraction near the high, or promoters buying - picks out future leaders before they "
             "qualify?",
    tags="early entry, episodic pivot, earnings gap, RS line, contraction, promoter buying", bar=None, run=run,
    method=__doc__.split("Signals (", 1)[1].split("Decision bar")[0].strip())
