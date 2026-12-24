# The big grid: every knob of the best system, tried in thousands of combinations (written 2026-12-23, before it was run)

User: "your job is to execute backtests on so many permutation and combinations and prepare a report by the time you're done".
**To beat (D):** picks + earnings gap-ups + idle cash in gold, the rules of canslim/gapgold.py. 35.8% a year / worst fall -27.6% (2016 to 18 Dec 2026).
**Simulator:** a fast copy of gapfill.simulate (daily decisions, next-open fills, 0.3% a side, gold 0.1%, idle cash 0%). It must reproduce the saved
runs of 23 Dec (A, B, C, D, K, double cost, a day late) day for day before anything else is run. If it doesn't, stop and fix.

**1. One change at a time.** Every value of every knob, all others as in D. For understanding, not for choosing.
**2. The grid.** Random combinations of all knobs at once (fixed seed), as many as run in a reasonable time, at least 20,000. Knobs: entry rules (nearness to
the high, profit growth, sales, 3-year growth, ROE, RS, margin rule, trend rule, liquidity, how stretched), ranking, number of stocks, per-industry cap,
sell rule (what a holding must still pass, rank limit, days in a row), stop, trailing stop, market filter for buying and for selling, wait after a sale,
position size, gap-up definition, gap-up stop / trail / time limit / slots / giving way / market filter, where idle cash sits.
**3. Choosing uses 2016-22 only.** Three contenders, fixed now:
  - P1 "best of the grid": highest return a year among combinations ahead of D in both 2016-19 and 2020-22 with a worst fall no more than 3 points deeper.
  - P2 "sturdy": for each knob the value with the best average over the whole grid, taken only if it beats D's value on average in both halves; else D's value.
  - P3 "basket": the money split equally over the 20 best by P1's rule.
**4. 2023 to 18 Dec 2026 is then looked at once for these three.** A contender replaces D only if it makes more a year than D there too, worst fall over
the whole time no more than 3 points deeper, and still ahead of D over the whole time at double costs, with buys a day late, and with each side's 5 best
stocks removed. Otherwise D stays.
**5. How much of it is luck?**
  - Walk-forward: each 1 January from 2019 pick the best combination on the years before (rule of P1), use it for that year. Against D.
  - Chance that the best in one half of the months is below the middle of the grid in the other half (CSCV, 12 blocks).
  - Reality check: chance that the best of this many combinations would beat D by this much if none were really better (block bootstrap).
**6. Mixes.** D with plain momentum + gold and with gold / Nifty, in 10% steps, set back monthly or yearly. Same rule: chosen on 2016-22, checked after.

**Weakness, stated first:** all these years were used many times before, and D was itself chosen after seeing 2023-26, so 2023-26 is not a clean test for
anyone and leans towards D. Delisted stocks are missing. Nothing in the live system changes because of this study without the user's yes.

## Addendum (2026-12-23, after the simulator check, before any grid run)
Simulator check: 8 of 8 saved runs reproduced to 1e-14, same number of trades.
The grid has two halves of equal size: **wide** (every knob drawn at random) and **near** (each knob keeps D's value with chance 2/3, else drawn at random).
P1 and P3 choose from both. P2's averages use the near half, because they are about changing D. Fixed seeds 1 (wide) and 2 (near).
