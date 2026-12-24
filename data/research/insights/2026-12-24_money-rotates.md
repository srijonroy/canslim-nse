---
title: Money rotates. Does following it pay?
date: 2026-12-24
status: The observation is right; trading on it failed
tags: rotation, momentum, gold, Bitcoin, Nasdaq-100, several systems
takeaway: Stocks, gold, Bitcoin and US technology take turns, and the leader of the last 3 months beat the others in the next month (+5.6% against +2.0%, 2016 to 2026). But moving the money there each month fell 70% to 84% on the way, and since 2023 the lead is only 1.2 points. Holding several pieces at once did better than chasing the leader.
source: canslim/studies/recheck/rotation.py, rotation_systems.py, data/tune/better-system/PLAN15.md (pass marks written before the runs)
---
| 2016 to 23 Dec 2026, after costs, before tax | a year | worst fall | 2016-22 | 2023-26 |
|---|---|---|---|---|
| Everything in the leader of the last 3 months | 44.8% | -80.4% | 58.3% | 23.7% |
| Half each in the two leaders of the last 6 months | 45.7% | -49.0% | 50.8% | 37.1% |
| Equal parts of all four, no switching | 36.6% | -33.1% | 38.3% | 33.5% |
| Leader of the last 6 months, without Bitcoin | 26.9% | -29.6% | 22.8% | 34.2% |
| **New mix, no switching** | **45.8%** | **-25.0%** | 45.9% | 45.4% |
| Picks + gap-ups + gold, no switching | 35.6% | -28.2% | 31.9% | 41.8% |

Pieces: our picks + gap-ups without gold, gold, Bitcoin, the Nasdaq-100 fund in rupees. Decided once a month, traded a day later.

**How often each led a month:** Bitcoin 47%, our stocks 21%, gold 17%, Nasdaq 14%. The leader of the last 3 months led again in 36% of months; chance is 25%.

**Between whole systems.** Moving to the best system of the last 1, 3 or 6 months made 29.5% to 35.3% a year. A quarter in each of four systems, no switching: 34.0%, worst fall -24.1%.

**In the app.** Paper portfolio, "All side by side": every system from 1 January 2026 with Rs 10 lakh, and who led each month (`canslim/sidebyside.py`, nightly).
