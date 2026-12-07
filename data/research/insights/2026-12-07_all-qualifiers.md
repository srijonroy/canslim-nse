---
title: Buy every stock that qualifies, not at most 10
date: 2026-12-07
status: Tested, not adopted
tags: sizing
takeaway: Keeping the cap of 10 is better. More than 10 stocks qualified in 22% of weeks since 2016 (over half the weeks in 2023-26), but the extra names are the lower-RS ones, and making room for them means trimming the winners: return fell in both periods (2016-22 23.5% vs 25.6%, 2023+ 29.1% vs 34.4%). Splitting all the money across whatever qualifies raised 2016-22 return to 29.4% but the worst fall deepened to -32.4% (Sharpe 0.94 vs 1.34).
source: canslim/experiments/all_qualifiers.py, data/tune/all-qualifiers/results.csv
---
**Question.** Does holding every passing stock beat the 10-slot cap?

**Method.** Live rules and ranking, 0.3% cost each side, next-open fills. Trims to fund new buys also pay 0.3%. Idle cash earns 6% a year in the backtest, as in every other test.

**Decision bar (fixed before running).** Sharpe at least 0.03 higher than the current system in BOTH halves of 2016-22 (2016-19, 2020-22), worst drop no more than 3 points deeper, and the large-cap-only Sharpe not lower.

| period | variant | CAGR % | Sharpe | maxDD % | invested % | trades/yr | big Sharpe | Sharpe 16-19 | CAGR 16-19 | Sharpe 20-22 | CAGR 20-22 | passes bar |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2016-22 | current (max 10) | 25.6 | 1.34 | -21.1 | 44.0 | 39.0 | 0.03 | 1.01 | 18.4 | 1.72 | 35.7 | False |
| 2023+ | current (max 10) | 34.4 | 1.41 | -14.2 | 63.0 | 56.0 | 1.63 |  |  |  |  | False |
| 2016-22 | every qualifier, max 10% each | 23.5 | 1.27 | -20.6 | 42.0 | 46.0 | 0.01 | 0.91 | 16.3 | 1.66 | 33.5 | False |
| 2023+ | every qualifier, max 10% each | 29.1 | 1.32 | -17.4 | 58.0 | 82.0 | 1.67 |  |  |  |  | False |
| 2016-22 | every qualifier, max 10%, no industry limit | 23.4 | 1.26 | -20.6 | 42.0 | 46.0 | 0.01 | 0.91 | 16.3 | 1.64 | 33.3 | False |
| 2023+ | every qualifier, max 10%, no industry limit | 28.5 | 1.29 | -17.9 | 58.0 | 83.0 | 1.67 |  |  |  |  | False |
| 2016-22 | every qualifier, fully invested | 29.4 | 0.94 | -32.4 | 77.0 | 46.0 | -0.71 | 0.5 | 18.2 | 1.54 | 45.6 | False |
| 2023+ | every qualifier, fully invested | 32.8 | 1.18 | -23.7 | 70.0 | 82.0 | 1.92 |  |  |  |  | False |

**Decision.** No variant passes the bar; keep at most 10 stocks.

Keeping the cap of 10 is better. More than 10 stocks qualified in 22% of weeks since 2016 (over half the weeks in 2023-26), but the extra names are the lower-RS ones, and making room for them means trimming the winners: return fell in both periods (2016-22 23.5% vs 25.6%, 2023+ 29.1% vs 34.4%). Splitting all the money across whatever qualifies raised 2016-22 return to 29.4% but the worst fall deepened to -32.4% (Sharpe 0.94 vs 1.34).
