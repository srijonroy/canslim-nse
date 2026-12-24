---
title: Selling CAN SLIM stocks once a week instead of daily
date: 2026-12-23
status: Tested, not adopted
tags: selling, timing, weekly, stop
takeaway: No real difference. Checking sells once a week made 20.5% a year on the average weekday against 20.4% daily for our system, and 37.0% against 35.8% with gap-ups and gold. The weekday mattered far more than daily or weekly: 17.5% to 25.2% a year. Thursday was best in every comparison, but it was picked out after seeing five results.
source: canslim/studies/gold_gaps/test.py weekly, data/tune/better-system/PLAN10.md (written before the test)
---
A year, 2016 to 18 Dec 2026 (worst fall). Weekly = a stock failing the rules on that day is sold at the next open.

| | our system | picks + gap-ups + gold |
|---|---|---|
| Daily, 3 failing scans in a row (now) | 20.4% (-26.1%) | 35.8% (-27.6%) |
| Weekly rule check, 8% stop daily, average of 5 weekdays | 19.4% (-27.5%) | 35.7% (-22.8%) |
| Weekly rule check and weekly stop, average | 20.5% (-28.8%) | 37.0% (-24.9%) |
| the same, worst weekday to best | 17.5% to 25.2% | 34.2% to 44.6% |

It needed at least 4 of 5 weekdays ahead of daily: 2 were for our system, 3 (two of them by almost nothing) for the other. Weekly selling did not cut the number of trades.

**By weekday**, a year (worst fall):

| sold on | our system, stop daily | our system, all weekly | gap-ups + gold, stop daily | gap-ups + gold, all weekly |
|---|---|---|---|---|
| Daily (now) | 20.4% (-26.1%) | | 35.8% (-27.6%) | |
| Monday | 17.7% (-29.4%) | 18.8% (-30.5%) | 33.3% (-27.9%) | 34.2% (-30.1%) |
| Tuesday | 16.9% (-29.4%) | 17.5% (-32.1%) | 32.5% (-22.9%) | 34.6% (-24.3%) |
| Wednesday | 19.1% (-28.8%) | 20.9% (-31.2%) | 34.0% (-22.3%) | 35.8% (-23.2%) |
| Thursday | 23.8% (-24.9%) | 25.2% (-25.1%) | 43.3% (-19.6%) | 44.6% (-21.8%) |
| Friday | 19.5% (-24.9%) | 20.1% (-25.2%) | 35.1% (-21.5%) | 35.8% (-24.9%) |

**Why not Thursday:** it was known to be the best day only after seeing all five results, and there is no good reason why it would keep winning. The one plus for weekly was a smaller worst fall with gap-ups and gold; our system did not get it.
