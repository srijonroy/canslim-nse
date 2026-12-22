---
title: When to act: daily, weekly, or daily with confirmation
date: 2026-12-07
status: Adopted 7 Dec 2026 (sell after 3 failing scans)
tags: method, sell rules
takeaway: weekly, Monday, weekly, Thursday, daily, sell after 3 failing days pass the bar
source: canslim/experiments/check_timing.py, data/tune/check-timing/results.csv
---
**Question.** Which way of acting on the rules works best on the realistic (daily) backtest?

**Method.** Daily build (today's data); base = act every day as the live paper portfolio does now.

**Decision bar (fixed before running).** Sharpe at least 0.03 higher than the current system in BOTH halves of 2016-22 (2016-19, 2020-22), worst drop no more than 3 points deeper, and the large-cap-only Sharpe not lower.

| period | variant | CAGR % | Sharpe | maxDD % | invested % | trades/yr | big Sharpe | Sharpe 16-19 | CAGR 16-19 | Sharpe 20-22 | CAGR 20-22 | passes bar |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2016-22 | daily (live now) | 19.4 | 0.96 | -24.7 | 43.0 | 71.0 | -0.05 | 0.42 | 10.8 | 1.53 | 31.6 | False |
| 2023+ | daily (live now) | 29.4 | 1.21 | -15.0 | 62.0 | 98.0 | 1.23 |  |  |  |  | False |
| 2016-22 | weekly, Monday | 21.4 | 1.03 | -26.2 | 43.0 | 39.0 | -0.01 | 0.55 | 12.9 | 1.58 | 33.3 | True |
| 2023+ | weekly, Monday | 25.9 | 1.02 | -14.9 | 62.0 | 61.0 | 1.25 |  |  |  |  | False |
| 2016-22 | weekly, Tuesday | 20.4 | 0.99 | -27.5 | 44.0 | 38.0 | -0.08 | 0.61 | 13.4 | 1.4 | 30.2 | False |
| 2023+ | weekly, Tuesday | 30.6 | 1.37 | -14.8 | 60.0 | 54.0 | 1.3 |  |  |  |  | False |
| 2016-22 | weekly, Wednesday | 19.9 | 0.97 | -29.9 | 44.0 | 40.0 | -0.04 | 0.35 | 10.1 | 1.64 | 34.1 | False |
| 2023+ | weekly, Wednesday | 39.7 | 1.75 | -11.6 | 64.0 | 53.0 | 1.54 |  |  |  |  | False |
| 2016-22 | weekly, Thursday | 24.0 | 1.25 | -21.5 | 44.0 | 40.0 | 0.07 | 0.78 | 15.8 | 1.77 | 35.5 | True |
| 2023+ | weekly, Thursday | 42.8 | 1.82 | -13.5 | 64.0 | 53.0 | 1.63 |  |  |  |  | False |
| 2016-22 | weekly, Friday | 22.2 | 1.13 | -18.5 | 44.0 | 38.0 | 0.28 | 0.74 | 14.6 | 1.55 | 32.8 | False |
| 2023+ | weekly, Friday | 30.6 | 1.26 | -16.3 | 63.0 | 54.0 | 1.53 |  |  |  |  | False |
| 2016-22 | daily, sell after 3 failing days | 24.8 | 1.21 | -23.8 | 49.0 | 47.0 | -0.04 | 0.59 | 13.8 | 1.92 | 40.7 | True |
| 2023+ | daily, sell after 3 failing days | 36.6 | 1.51 | -15.3 | 66.0 | 58.0 | 1.56 |  |  |  |  | False |
| 2016-22 | daily, sell after 5 failing days | 24.5 | 1.1 | -30.6 | 53.0 | 39.0 | -0.01 | 0.63 | 14.9 | 1.61 | 38.1 | False |
| 2023+ | daily, sell after 5 failing days | 37.9 | 1.55 | -15.3 | 68.0 | 47.0 | 1.68 |  |  |  |  | False |
| 2016-22 | weekly Friday, results 2 weeks late | 19.4 | 0.97 | -18.9 | 42.0 | 35.0 | 0.22 | 0.6 | 12.6 | 1.36 | 28.8 | False |
| 2023+ | weekly Friday, results 2 weeks late | 29.5 | 1.22 | -16.6 | 64.0 | 56.0 | 1.45 |  |  |  |  | False |

**Decision.** weekly, Monday, weekly, Thursday, daily, sell after 3 failing days pass the bar
