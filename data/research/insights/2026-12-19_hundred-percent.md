---
title: Can the system make 100% in a year? The missing piece is earnings gap-ups
date: 2026-12-19
status: Running as a separate experimental paper portfolio
tags: earnings gap-up, idle cash, concentration, leverage, CAN SLIM
takeaway: Filling the empty slots with stocks that jump on heavy volume right after their results lifted the backtest from 23% to 35% a year (2016 to 7 Dec 2026) with the same worst fall (-23%). It helped in 2016-19, 2020-22 and 2023 onwards, and beat all 40 runs with random stocks in the same slots. It did not help in 2026 so far. 100% in one year stays rare: about a 3% chance with 10 stocks and 9% with 5. Borrowing at 2x raises it to about 30%, with a worst fall near -50%.
source: canslim/studies/hundred_percent/
---
**Question.** The user feels the system could cross 100% in a year. What is missing?

**Where the money leaks (2016-2026).** Of 895 cases of a liquid stock doubling in a calendar year, 772 never passed the rules, mostly because of ROE. 14% of our buys doubled within a year of the purchase, but only 1.4% of trades collected it; 272 of 559 sales were bought back within about three months. Perfect monthly foresight of the best 5 stocks in our own pool would make about 121% a year, so a steady 100% is not realistic without borrowing.

**Gap-up rule.** First or second session after the results: open 3%+ up, close 7%+ up, volume 3x normal; bought at the next open into a slot CAN SLIM leaves free. Sold 8% below the buy price or 25% below the peak, or when CAN SLIM needs the slot. If it qualifies for CAN SLIM it becomes a normal holding.

| 2016 to 7 Dec 2026, cash earns nothing, before tax | 2016-19 | 2020-22 | 2023+ | All | Worst fall |
|---|---|---|---|---|---|
| Live rules | 11.8% | 31.0% | 29.5% | 23.2% | -24.1% |
| **+ gap-ups, 10 slots** | 23.4% | 44.6% | 39.3% | **34.8%** | -23.3% |
| + gap-ups, 5 slots | 32.9% | 46.9% | 36.6% | 38.1% | -32.7% |
| Random stocks in those slots (40 runs) | 15.1% | 34.6% | 29.9% | 25.5% (20.8-29.4) | -32.3% |
| Same jump, not on results | 5.8% | 22.9% | 21.2% | 15.9% | -44.6% |

**Trying to break it.** Other thresholds and exits: 29.5-35.3%. Buying a day late: 30.7%. Double cost: 30.1%; 1% a side: 23.9%. Without its 5 best stocks: 26.9% (live rules without theirs: 13.6%). Days locked at one price: no change. With 5 slots and without the 5 best stocks, 2023+ falls to 16.6%, so 5 slots lean on a few names.

**What did not work.** Dropping or easing the ROE and 3-year rules (12-23%), moving-average exits, a 20% trailing stop. A looser sell rule (RS 60, 30% off the high) made 26.9% but with a -33.5% worst fall.

**Caveats.** About 100 settings were tried, on years already used many times. 2026 so far: 42.7% with gap-ups vs 45.4% without; since 30 Sep 7.4% vs 7.8%. The gap-up idea itself came out of an earlier tournament on the same years. Borrowing was modelled at 12% a year without margin calls, so real results would be worse.

**Decision.** The main portfolio is unchanged. Gap-ups run beside it as a separate experimental paper portfolio from 2026-12-19 (`canslim/gapfill.py`).
