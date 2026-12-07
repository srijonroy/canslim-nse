"""Weekly vs daily checks in the backtest (user, 2026-12-07: "why is the backtest doing it weekly, why not daily").

Every backtest so far used research.build(step=5): the rules, the rank-30 sell and new buys were checked every 5th
trading day, while the live scan (and the paper portfolio) checks them every day. Stops were already on daily
closes. tune.build_daily() has the same inputs on every trading day. This re-runs the live system and the decisions
just discussed (7 stocks, stops 8% / 13% / 20%) both ways. The standard bar is applied among the daily runs
(each against the daily current system).
"""
import pandas as pd

from canslim.exp import STANDARD, Ctx, Experiment, Outcome, Variant, md_table, measure

_S1 = {"sell_confirm": 1}                 # as recorded: sell at the first failing check
VARIANTS = [Variant("current (10 stocks, no stop)", cfg=_S1),
            Variant("7 stocks", cfg={**_S1, "n": 7}),
            Variant("8% stop", cfg={**_S1, "stop": 0.08}),
            Variant("13% stop", cfg={**_S1, "stop": 0.13}),
            Variant("20% stop", cfg={**_S1, "stop": 0.20}),
            Variant("7 stocks, 20% stop", cfg={**_S1, "n": 7, "stop": 0.20})]


def run(ctx) -> Outcome:
    rows = []
    for label, c in (("weekly", Ctx(daily=False)), ("daily", Ctx(daily=True))):
        for v in VARIANTS:
            for r in measure(c, v):
                rows.append({"checks": label, **r})
                print(f"  {label:<6} {r['period']:<8} {v.name:<30} CAGR {r['CAGR %']:>5}  Sharpe {r['Sharpe']:>5}  "
                      f"maxDD {r['maxDD %']:>6}", flush=True)
    t = pd.DataFrame(rows)
    D = t[(t.checks == "daily") & (t.period == "2016-22")].set_index("variant")
    base = D.iloc[0]
    passed = [n for i, (n, r) in enumerate(D.iterrows()) if i > 0 and STANDARD.test(r, base)]
    t["passes bar"] = [r.checks == "daily" and r.period == "2016-22" and r.variant in passed for r in t.itertuples()]
    decision = (", ".join(passed) + " pass the bar with daily checks") if passed else "no variant passes the bar with daily checks"
    return Outcome(t, decision, decision, md_table(t),
                   "Passed the bar - needs a decision" if passed else "Tested, not adopted", tested=len(VARIANTS) - 1)


EXPERIMENT = Experiment(slug="daily-checks", title="Backtest with daily checks instead of weekly",
                        question="Does checking the rules every day (as the live scan does) change the results "
                                 "or the decisions on stops and number of stocks?",
                        tags="method, sell rules, sizing", run=run)
