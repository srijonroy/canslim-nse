"""When should the live system act: every day, once a week, or daily with a confirmation? (user, 2026-12-07)

All on today's data with the daily build (tune.build_daily), same rules, 10 stocks, no stop, next-open fills,
0.3% cost each side. The base is how the live paper portfolio acts now (every day). Variants:
  * weekly on each weekday (decide at that day's close, trade next open) - to see that "weekly" is not one lucky day
  * daily, but sell only after 3 / 5 failing checks in a row (buys still daily)
  * weekly (Friday) with company results reaching the scan 10 trading days late - what the live results lag costs
The standard bar is applied (2016-22 only) against the daily base.
"""
from canslim import tune
from canslim.exp import Ctx, Experiment, Variant, compare

LAG = 10                                      # trading days (~2 weeks), as seen live in Nov 2026
FUND = ["np_yoy", "sales_yoy", "streak", "ttm_cagr3", "roe", "npm_chg", "np_pos"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]


def weekday(i):
    return lambda ctx: ctx.score[ctx.score.index.weekday == i]


def lagged_friday(ctx):
    L = ctx.lab
    S = dict(L.S)
    for k in FUND:
        S[k] = S[k].shift(LAG)
    sc = tune.book_score(S, L.U, S["np_yoy"].notna(), ctx.rules)
    return sc[sc.index.weekday == 4]


VARIANTS = ([Variant("daily (live now)", cfg={"sell_confirm": 1})]
            + [Variant(f"weekly, {d}", score=weekday(i), cfg={"sell_confirm": 1}) for i, d in enumerate(DAYS)]
            + [Variant("daily, sell after 3 failing days", cfg={"sell_confirm": 3}),
               Variant("daily, sell after 5 failing days", cfg={"sell_confirm": 5}),
               Variant("weekly Friday, results 2 weeks late", score=lagged_friday, cfg={"sell_confirm": 1})])

INNER = Experiment(slug="check-timing", title="", question="", tags="", variants=VARIANTS)


def run(ctx):
    return compare(Ctx(daily=True), INNER)


EXPERIMENT = Experiment(
    slug="check-timing", title="When to act: daily, weekly, or daily with confirmation",
    question="Which way of acting on the rules works best on the realistic (daily) backtest?",
    tags="method, sell rules", run=run,
    method="Daily build (today's data); base = act every day as the live paper portfolio does now.")
