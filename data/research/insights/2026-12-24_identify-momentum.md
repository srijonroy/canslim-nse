---
title: Which sign identifies momentum?
date: 2026-12-24
status: Measured; one rule change passed its test and is a paper portfolio since 24 Dec 2026
tags: momentum, results gap-up, 52-week high, 200-day average, volume, relative strength
takeaway: The best sign is a stock that jumps on its results while it is already among the strongest 20%. It beat the average stock by 6.9 points over the next 3 months (168 cases, 2016 to 2026). A volume jump without results, the first close above the 200-day average and "just turning strong" do not work. Giving those strong jumps a slot at once lifts picks + gap-ups + gold from 35.6% to 38.4% a year, all of it since 2020.
source: canslim/studies/recheck/momentum_signs.py, strong_gaps.py, strong_gaps_break.py, data/tune/better-system/PLAN16.md (signs and pass marks written before the runs)
---
Bought at the next open, every liquid NSE stock including dead ones, 2016 to 23 Dec 2026, before costs. "Extra" = more than the average liquid stock over the same 3 months.

| Sign | cases | extra, 3 months | 2016-22 | 2023-26 | t |
|---|---|---|---|---|---|
| **Results gap-up, already strong** | 168 | **+6.9** | +7.9 | +6.5 | 2.2 |
| Any results gap-up | 677 | +4.6 | +4.6 | +4.6 | 3.6 |
| Our full list | 886 | +4.1 | +3.3 | +5.0 | 1.7 |
| Our price rules without earnings | 9,725 | +3.3 | +3.4 | +3.1 | 3.4 |
| Strongest 10% over 12 months | 8,551 | +2.8 | +2.3 | +3.4 | 3.0 |
| First new 1-year high | 4,808 | +1.5 | +1.7 | +1.3 | 3.0 |
| Strongest 10% last month | 8,667 | +1.2 | +1.0 | +1.4 | 2.0 |
| Just turning strong | 366 | +0.1 | +0.2 | +0.1 | 0.5 |
| Up 5% on 3x volume, no results | 24,926 | -0.5 | -0.7 | -0.4 | -1.9 |
| First close above the 200-day average | 3,268 | -1.9 | -0.9 | -2.6 | -2.4 |

With most signs the middle case loses to the average stock: a few big winners make the gain. That is why the 8% stop and holding winners matter.

**Whole assets.** Gold and Bitcoin do better above their 100-day average (gold +1.6% a month against +0.8%, Bitcoin +9.2% against +0.1%). For the Nasdaq it is the other way round.

**The rule change (F2).** A results gap-up in a stock already in the strongest 20% is bought at once; if all 10 slots are full, the holding with the smallest gain is sold. Picks + gap-ups + gold: 38.4% a year, worst fall -27.5%, against 35.6% and -28.2% (2016-22 34.8 against 31.9, 2023-26 44.6 against 41.8). Double costs 32.5 against 30.3; a day late 38.5 against 34.6; without its 3 best such trades 36.7 against 33.7; other strength limits 36.0 to 37.7. Random strong stocks in the same slots: middle 32.7, none of 100 runs reached 38.4.

**Weak spot.** 2016-19 had 10 such jumps and the result is the same with and without the rule, so all the evidence is from 2020 on (44.8% against 40.4%). It was behind in 2024.

**In the app since 24 Dec 2026** as "Strong results jumps first" (`canslim/strongjump.py`), from 1 January 2026. The app's own code backtests at 38.1% a year, worst fall -28.5%, against 34.9% and -29.2% without the rule. This year to 23 Dec it is slightly behind: +33.2% against +34.9%.

**Later on 24 Dec** the user decided that a picked stock is always bought, with new money if needed (PLAN17). With that: 37.4% a year, worst fall -20.0%, against 35.7% and -21.3% without the strong-jump rule; this year to 23 Dec +28.3% against +26.0%.

**How it behaves.** 66 of the 121 strong jumps bought since 2016 were sold within 3 trading days, mostly because a CAN SLIM stock took the slot back, and earned nothing on average (+0.0%). The other 55 earned +8.5% on average, half of them at a profit. In 2026 it was 24 of 34 (test started in 2016).
