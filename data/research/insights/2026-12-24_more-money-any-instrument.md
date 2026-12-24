---
title: Our stocks with gold futures on top and a slice of Bitcoin
date: 2026-12-24
status: Passed its test; paper portfolio since 2026-12-24
tags: gold futures, Bitcoin, borrowing, hedging, shorting, allocation, tax
takeaway: The way to more money was not better stock rules but adding things that earn at other times. 70% picks + gap-ups + gold, 20% Bitcoin only while it is above its 100-day average, 10% cash as margin, and gold futures worth half the portfolio on top made 45.6% a year with a worst fall of -24.9%, against 35.6% / -28.2% for picks + gap-ups + gold alone (2016 to 23 Dec 2026). It is behind in 2026 (8.9% against 23.1%), and the extra depends on Bitcoin and gold rising again.
source: canslim/studies/recheck/more_money.py, more_money_x.py, data/tune/better-system/PLAN13.md (pass marks written before the runs)
---
| 2016 to 23 Dec 2026, after costs, before tax | a year | 2016-22 | 2023-26 | worst fall |
|---|---|---|---|---|
| Picks + gap-ups + gold (today's best) | 35.6% | 31.9% | 41.8% | -28.2% |
| **The new mix** | **45.6%** | 45.0% | 46.2% | **-24.9%** |
| The new mix with 10% Bitcoin | 41.9% | 38.9% | 46.8% | -23.7% |
| The new mix without Bitcoin | 37.7% | 32.4% | 47.2% | -24.8% |
| After tax: today's best / the new mix (estimate) | 28.6% / 36.2% | 25.4% / 36.3% | 34.2% / 35.7% | |

**What failed.** Borrowing: 1.5x made 46.0% but fell 43%, 2x made 55.3% and fell 57%. Shorting Nifty futures when the market is weak: 34.6%, slightly smaller falls. Shorting the 10 weakest big stocks: lost 7.5% a year on its own. Half gold, half Nasdaq for spare cash: 34.6%.

**Trying to break it.** Double costs 42.6%. Bitcoin bought a day late 44.2%. Started in any half-year from 2016 to mid-2024: ahead 18 of 18 times. In reshuffled histories it was behind today's best in 3.9%. Other Bitcoin rules (50 days, 200 days, always held) at 20%: 42.4% to 44.9%.

**Where it breaks.** If Bitcoin makes only a quarter of its past average gain: 37.1%. If gold only earns back the cost of the futures: 39.2%. **If both happen: 31.1%, worse than today's best.** Bitcoin was picked knowing that it rose about 110 times in these years, so the quarter case is the fairer guide.

**By year** (new mix / today's best): 2016 33 / 21, 2017 161 / 90, 2018 -16 / -3, 2019 56 / 18, 2020 112 / 81, 2021 64 / 74, 2022 -15 / -16, 2023 87 / 95, 2024 63 / 59, 2025 38 / 7, 2026 9 / 23.

**In practice.** Bitcoin on an exchange registered in India: gains taxed at 30% plus cess, losses can't be set off, 1% held back on every sale. Gold through MCX's small contracts, which settle in cash every day, so the 10% cash is needed. On 22 Dec 2026 Bitcoin (47,984 dollars) is under its 100-day average (70,135), so that part would now sit in cash.

## Where the waiting money should sit (added 2026-12-24)
The user asked about liquid funds or government bonds instead of cash. The Bitcoin part waits 40% of days; until now it earned nothing then. The margin cash earned 5%.

| | a year | worst fall |
|---|---|---|
| New mix, Bitcoin part waits in cash | 45.6% | -24.8% |
| **New mix, it waits in a liquid fund** | **46.0%** | **-24.5%** |
| New mix, it waits in 10-year government bonds | 45.9% | -24.4% |
| New mix, liquid fund also replaces the gold for the stock system's spare money | 42.3% | -24.5% |

Liquid fund 5.3% a year with no falls; 10-year bonds 5.8% a year with a worst fall of -6.4%. So: liquid fund for the Bitcoin part and the margin, gold stays for the stock system. (`canslim/studies/recheck/parked_cash.py`)

**Data.** The first run used rate and bond files with holes and four wrong days, and its numbers were thrown away. `checkdata.py` now stops these tests when a series has a hole or an unexplained jump. One wrong rupee rate (2 Nov 2023) was also removed; the figures at the top of this page did not change. Overnight rates before 23 Jun 2016 are not in the file: 6.2% a year assumed; 5% after 1 Oct 2026.

## Paper portfolio (since 2026-12-24)
View "New mix" on the Paper portfolio page, from 1 January 2026 (`canslim/newmix.py`). The live code trades Bitcoin at the daily close after the evening it sees the signal, resets the gold futures monthly and refills the margin when it runs low. Backtest of that code: 45.8% a year, worst fall -25.0%; quarter of Bitcoin's gain 37.9%; flat gold as well 32.0%. From 1 January to 23 December 2026: +14.0%, worst fall -20.8% (stocks part alone +34.9%, Nifty 500 0.0%).
