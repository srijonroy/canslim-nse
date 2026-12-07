"""Two chart rules from the user (2026-11-19): do they pick out future big winners, or only describe them afterwards?

1. "20-day hug" (user: the 4x-5x stocks all hug the 20 and keep going). Over the last 40 sessions: close at or above
   the 20-day EMA on >= 90% of days, the low came within 2% of the 20-day EMA on >= 3 days (it rides the line, not
   stretched far above it), close now within 8% of the 20-day EMA, 20-day EMA up >= 5% over 20 sessions.
2. "Momentum reset" (YouTube video): above a rising 200-day SMA, the 50-day rate of change was >= 30% at some point in
   the last 63 sessions and is now between -5% and +5% (the stock rested after a strong run).
Both also require price above a rising 200-day SMA. Signals count once per 20 sessions per stock (first day it holds).
Each is scored twice: on stocks NOT on the CAN SLIM list (an earlier entry) and on stocks ON the list (a better
CAN SLIM pick?), against a random 3% sample of the same group above a rising 200-day - the honest comparison, since
the rules require that too.
Yardstick: median 6-month return minus Nifty 500, % doubling within 12 months, % hitting -8% before +20%, and
% reaching 4x within 2 years (the user's "4x-5x" stocks).
Decision bar (fixed before running), in BOTH 2016-19 and 2020-22: median 6-month excess >= its baseline + 3 points
AND doubling rate >= 1.3x its baseline. 2023+ is shown, never used. A pass leads to a portfolio test, not adoption.
"""
import numpy as np
import pandas as pd

from canslim import tune
from canslim.exp import TUNE_OUT, Experiment, Outcome, md_table
from canslim.experiments import vcp
from canslim.experiments.early_signals import first_in


def fwd_max(c: pd.DataFrame, n: int) -> np.ndarray:
    """max close over the next n sessions (t+1 .. t+n), NaN where fewer than n remain."""
    r = c.iloc[::-1].rolling(n, min_periods=n).max().iloc[::-1].shift(-1)
    return r.values


def signals(ctx):
    lab = ctx.lab
    P, U = lab.P, lab.U
    h, lo, c = P["high"], P["low"], P["close"]
    liquid = vcp.daily(U.astype(float), c).fillna(0).astype(bool)
    on_list = vcp.daily(ctx.score.notna().astype(float), c).fillna(0).astype(bool)
    sma200 = c.rolling(200, min_periods=180).mean()
    up200 = (c > sma200) & (sma200 > sma200.shift(20)) & liquid
    e20 = c.ewm(span=20, adjust=False, min_periods=20).mean()
    above = (c >= e20).astype(float).rolling(40, min_periods=40).mean() >= .90
    touch = (lo <= 1.02 * e20).astype(float).rolling(40, min_periods=40).sum() >= 3
    near = c <= 1.08 * e20
    rising = e20 >= 1.05 * e20.shift(20)
    hug = first_in(above & touch & near & rising & up200)
    roc = c / c.shift(50) - 1
    reset = first_in((roc.rolling(63, min_periods=50).max() >= .30) & (roc.abs() <= .05) & up200)
    rnd = pd.DataFrame(np.random.default_rng(11).random(c.shape) < .03, index=c.index, columns=c.columns)
    base = up200 & rnd
    return {
        "OFF list: baseline (above rising 200-day)": base & ~on_list,
        "OFF list: 20-day hug": hug & ~on_list,
        "OFF list: momentum reset": reset & ~on_list,
        "ON list: baseline (any CAN SLIM pick)": rnd & on_list & liquid,
        "ON list: 20-day hug": hug & on_list,
        "ON list: momentum reset": reset & on_list,
    }


def run(ctx) -> Outcome:
    sig = signals(ctx)
    c = ctx.lab.P["close"]
    x4 = fwd_max(c, 504) / c.values                    # best close within 2 years / signal-day close
    nifty = ctx.index("NIFTY 500")
    halves = {**tune.HALVES, "2023+": ("2023-01-01", None)}
    rows = []
    for name, m in sig.items():
        for hn, (a, b) in halves.items():
            df = vcp.outcomes(ctx.lab, m, nifty, a, b, extra={"x4": x4})
            r = vcp.summarize(name, df, hn)
            if len(df):
                r["4x within 2y %"] = round((df.x4.dropna() >= 4).mean() * 100, 2) if df.x4.notna().any() else None
            rows.append(r)
            print(f"  {hn:<6} {name:<44} n {r['events']:>6}  6m {r.get('median 6m excess %')}  2x {r.get('doubled in 12m %')}"
                  f"  stop-first {r.get('-8% before +20% %')}  4x/2y {r.get('4x within 2y %')}", flush=True)
    E = pd.DataFrame(rows)
    ix = E.set_index(["group", "period"])

    def ok(g, hn):
        bname = ("OFF list: " if g.startswith("OFF") else "ON list: ") + \
                ("baseline (above rising 200-day)" if g.startswith("OFF") else "baseline (any CAN SLIM pick)")
        x, bb = ix.loc[(g, hn)], ix.loc[(bname, hn)]
        return x["median 6m excess %"] >= bb["median 6m excess %"] + 3 and x["doubled in 12m %"] >= 1.3 * bb["doubled in 12m %"]
    names = [n for n in sig if "baseline" not in n]
    passed = [g for g in names if all(ok(g, hn) for hn in tune.HALVES)]
    E["passes bar"] = [r.period in tune.HALVES and r.group in passed for r in E.itertuples()]
    out = TUNE_OUT / "ema20-hug"
    out.mkdir(parents=True, exist_ok=True)
    E.to_csv(out / "results.csv", index=False)
    decision = (", ".join(passed) + " pass the bar - next: portfolio test") if passed else "neither rule passes the bar"

    def line(g):
        return (f"{g}: 6m {ix.at[(g, '16-19'), 'median 6m excess %']}/{ix.at[(g, '20-22'), 'median 6m excess %']}%, "
                f"doubled {ix.at[(g, '16-19'), 'doubled in 12m %']}/{ix.at[(g, '20-22'), 'doubled in 12m %']}%, "
                f"4x/2y {ix.at[(g, '16-19'), '4x within 2y %']}/{ix.at[(g, '20-22'), '4x within 2y %']}%")
    takeaway = "2016-19 / 2020-22. " + "; ".join(line(g) for g in sig) + f". {decision}."
    return Outcome(E, decision, takeaway, md_table(E), "Passed the bar - needs a decision" if passed else "Tested, not adopted",
                   tested=len(names))


EXPERIMENT = Experiment(
    slug="ema20-hug", title="Riding the 20-day and the momentum reset: do they find future big winners?",
    question="Big winners hug the 20-day EMA and keep going; a YouTube rule buys when 50-day momentum resets to zero above "
             "a rising 200-day. Does either pick out stocks that go on to beat the market, before or within CAN SLIM?",
    tags="20 EMA, hug, ride the trend, momentum reset, rate of change, 200-day", bar=None, run=run,
    method=__doc__.split("1. ", 1)[1].split("Decision bar")[0].strip())
