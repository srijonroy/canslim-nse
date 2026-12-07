---
title: Backtest with daily checks instead of weekly
date: 2026-12-07
status: Tested, not adopted
tags: method, sell rules, sizing
takeaway: Checking the rules every day is WORSE than once a week: 2016-22 19.4% / Sharpe 0.96 / -24.7% vs 23.5% / 1.18 / -23.7% on the same (current) data with weekly decisions; 2023+ 29.4% vs 34.3%. Trades almost double (71 vs 40 a year) and the median holding falls from 23 to 8 days: stocks flicker in and out of the rules (52-week-high proximity, trend) for a day or two, get sold, and are bought back, paying 0.6% a round trip. With daily checks stops of 13-20% never fire (the daily rule check sells first). The weekly cache (15 Nov) gives 25.6% vs 23.5% on current data for weekly decisions in 2016-22 (2023+ identical); the baseline needs restating when the cache is rebuilt. The live scan and paper portfolio act daily, i.e. like the weaker version.
source: canslim/experiments/daily_checks.py, data/tune/daily-checks/results.csv
---
**Question.** Does checking the rules every day (as the live scan does) change the results or the decisions on stops and number of stocks?

**Decision bar (fixed before running).** Sharpe at least 0.03 higher than the current system in BOTH halves of 2016-22 (2016-19, 2020-22), worst drop no more than 3 points deeper, and the large-cap-only Sharpe not lower.

| checks | period | variant | CAGR % | Sharpe | maxDD % | invested % | trades/yr | big Sharpe | Sharpe 16-19 | CAGR 16-19 | Sharpe 20-22 | CAGR 20-22 | passes bar |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| weekly | 2016-22 | current (10 stocks, no stop) | 25.6 | 1.34 | -21.1 | 44.0 | 39.0 | 0.03 | 1.01 | 18.4 | 1.72 | 35.7 | False |
| weekly | 2023+ | current (10 stocks, no stop) | 34.4 | 1.41 | -14.2 | 63.0 | 56.0 | 1.63 |  |  |  |  | False |
| weekly | 2016-22 | 7 stocks | 30.0 | 1.33 | -26.3 | 53.0 | 33.0 | 0.03 | 0.87 | 19.0 | 1.86 | 45.8 | False |
| weekly | 2023+ | 7 stocks | 39.8 | 1.46 | -16.9 | 67.0 | 38.0 | 1.73 |  |  |  |  | False |
| weekly | 2016-22 | 8% stop | 24.9 | 1.32 | -18.9 | 43.0 | 40.0 | 0.06 | 1.0 | 17.9 | 1.69 | 34.6 | False |
| weekly | 2023+ | 8% stop | 29.7 | 1.24 | -17.9 | 61.0 | 61.0 | 1.63 |  |  |  |  | False |
| weekly | 2016-22 | 13% stop | 26.4 | 1.41 | -19.0 | 44.0 | 39.0 | 0.05 | 1.09 | 19.2 | 1.78 | 36.4 | False |
| weekly | 2023+ | 13% stop | 33.3 | 1.36 | -14.7 | 63.0 | 57.0 | 1.64 |  |  |  |  | False |
| weekly | 2016-22 | 20% stop | 26.1 | 1.38 | -19.0 | 44.0 | 39.0 | 0.08 | 1.09 | 19.2 | 1.72 | 35.7 | False |
| weekly | 2023+ | 20% stop | 34.4 | 1.41 | -14.2 | 63.0 | 56.0 | 1.63 |  |  |  |  | False |
| weekly | 2016-22 | 7 stocks, 20% stop | 30.8 | 1.38 | -23.3 | 53.0 | 33.0 | 0.08 | 0.96 | 20.3 | 1.86 | 45.8 | False |
| weekly | 2023+ | 7 stocks, 20% stop | 39.7 | 1.46 | -16.9 | 67.0 | 38.0 | 1.73 |  |  |  |  | False |
| daily | 2016-22 | current (10 stocks, no stop) | 19.4 | 0.96 | -24.7 | 43.0 | 71.0 | -0.05 | 0.42 | 10.8 | 1.53 | 31.6 | False |
| daily | 2023+ | current (10 stocks, no stop) | 29.4 | 1.21 | -15.0 | 62.0 | 98.0 | 1.23 |  |  |  |  | False |
| daily | 2016-22 | 7 stocks | 22.1 | 0.92 | -35.7 | 53.0 | 58.0 | -0.12 | 0.32 | 10.7 | 1.58 | 38.8 | False |
| daily | 2023+ | 7 stocks | 29.9 | 1.1 | -17.9 | 66.0 | 65.0 | 1.62 |  |  |  |  | False |
| daily | 2016-22 | 8% stop | 18.8 | 0.93 | -23.4 | 43.0 | 72.0 | -0.06 | 0.36 | 10.1 | 1.52 | 31.2 | False |
| daily | 2023+ | 8% stop | 30.5 | 1.27 | -14.8 | 62.0 | 100.0 | 1.23 |  |  |  |  | False |
| daily | 2016-22 | 13% stop | 19.4 | 0.96 | -24.7 | 43.0 | 71.0 | -0.05 | 0.42 | 10.8 | 1.53 | 31.6 | False |
| daily | 2023+ | 13% stop | 29.4 | 1.21 | -15.0 | 62.0 | 98.0 | 1.23 |  |  |  |  | False |
| daily | 2016-22 | 20% stop | 19.4 | 0.96 | -24.7 | 43.0 | 71.0 | -0.05 | 0.42 | 10.8 | 1.53 | 31.6 | False |
| daily | 2023+ | 20% stop | 29.4 | 1.21 | -15.0 | 62.0 | 98.0 | 1.23 |  |  |  |  | False |
| daily | 2016-22 | 7 stocks, 20% stop | 22.1 | 0.92 | -35.7 | 53.0 | 58.0 | -0.12 | 0.32 | 10.7 | 1.58 | 38.8 | False |
| daily | 2023+ | 7 stocks, 20% stop | 29.9 | 1.1 | -17.9 | 66.0 | 65.0 | 1.62 |  |  |  |  | False |

**Decision.** No variant passes the bar with daily checks. Weekly decisions beat daily ones.

Checking the rules every day is WORSE than once a week: 2016-22 19.4% / Sharpe 0.96 / -24.7% vs 23.5% / 1.18 / -23.7% on the same (current) data with weekly decisions; 2023+ 29.4% vs 34.3%. Trades almost double (71 vs 40 a year) and the median holding falls from 23 to 8 days: stocks flicker in and out of the rules (52-week-high proximity, trend) for a day or two, get sold, and are bought back, paying 0.6% a round trip. With daily checks stops of 13-20% never fire (the daily rule check sells first). The weekly cache (15 Nov) gives 25.6% vs 23.5% on current data for weekly decisions in 2016-22 (2023+ identical); the baseline needs restating when the cache is rebuilt. The live scan and paper portfolio act daily, i.e. like the weaker version.
