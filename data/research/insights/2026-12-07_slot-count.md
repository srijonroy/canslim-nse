---
title: How many stocks to hold: 5 to 15
date: 2026-12-07
status: Tested, not adopted
tags: sizing
takeaway: Fewer stocks = more money invested = more return AND deeper falls; return per unit of risk (Sharpe) is flat at 1.33-1.41 from 5 to 15 stocks. 7 stocks: 30.0% a year, worst fall -26.3% (vs 25.6% / -21.1% at 10); 2023+ 39.8% / -16.9% vs 34.4% / -14.2%. The number of stocks is a risk dial, not an edge; no size passes the bar.
source: canslim/experiments/slot_count.py, data/tune/slot-count/results.csv
---
**Question.** Is 10 slots a good choice, or would 7 (or another number) be better?

**Method.** Live rules, 0.3% cost each side, next-open fills; each slot 1/N of the portfolio at the buy.

**Decision bar (fixed before running).** Sharpe at least 0.03 higher than the current system in BOTH halves of 2016-22 (2016-19, 2020-22), worst drop no more than 3 points deeper, and the large-cap-only Sharpe not lower.

| period | variant | CAGR % | Sharpe | maxDD % | invested % | trades/yr | big Sharpe | Sharpe 16-19 | CAGR 16-19 | Sharpe 20-22 | CAGR 20-22 | passes bar |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2016-22 | 10 (current) | 25.6 | 1.34 | -21.1 | 44.0 | 39.0 | 0.03 | 1.01 | 18.4 | 1.72 | 35.7 | False |
| 2023+ | 10 (current) | 34.4 | 1.41 | -14.2 | 63.0 | 56.0 | 1.63 |  |  |  |  | False |
| 2016-22 | 5 slots | 35.3 | 1.35 | -29.3 | 61.0 | 28.0 | -0.05 | 0.81 | 20.9 | 2.01 | 56.9 | False |
| 2023+ | 5 slots | 34.2 | 1.09 | -21.3 | 69.0 | 27.0 | 1.8 |  |  |  |  | False |
| 2016-22 | 6 slots | 32.5 | 1.34 | -28.5 | 57.0 | 31.0 | -0.03 | 0.86 | 20.3 | 1.9 | 50.2 | False |
| 2023+ | 6 slots | 40.8 | 1.46 | -17.3 | 68.0 | 33.0 | 1.64 |  |  |  |  | False |
| 2016-22 | 7 slots | 30.0 | 1.33 | -26.3 | 53.0 | 33.0 | 0.03 | 0.87 | 19.0 | 1.86 | 45.8 | False |
| 2023+ | 7 slots | 39.8 | 1.46 | -16.9 | 67.0 | 38.0 | 1.73 |  |  |  |  | False |
| 2016-22 | 8 slots | 29.8 | 1.41 | -25.1 | 50.0 | 36.0 | 0.01 | 0.99 | 19.8 | 1.89 | 44.1 | False |
| 2023+ | 8 slots | 35.5 | 1.35 | -17.1 | 65.0 | 43.0 | 1.63 |  |  |  |  | False |
| 2016-22 | 9 slots | 26.8 | 1.33 | -23.1 | 47.0 | 38.0 | 0.02 | 0.99 | 18.9 | 1.71 | 37.9 | False |
| 2023+ | 9 slots | 32.3 | 1.25 | -16.3 | 64.0 | 51.0 | 1.65 |  |  |  |  | False |
| 2016-22 | 12 slots | 23.1 | 1.33 | -17.6 | 38.0 | 40.0 | 0.04 | 0.96 | 16.1 | 1.74 | 32.8 | False |
| 2023+ | 12 slots | 29.8 | 1.29 | -13.4 | 60.0 | 69.0 | 1.63 |  |  |  |  | False |
| 2016-22 | 15 slots | 20.2 | 1.32 | -14.0 | 32.0 | 42.0 | 0.05 | 0.98 | 14.5 | 1.7 | 28.0 | False |
| 2023+ | 15 slots | 30.3 | 1.51 | -14.0 | 53.0 | 77.0 | 1.57 |  |  |  |  | False |

**Decision.** No variant passes the bar; 10 kept.

Fewer stocks = more money invested = more return AND deeper falls; return per unit of risk (Sharpe) is flat at 1.33-1.41 from 5 to 15 stocks. 7 stocks: 30.0% a year, worst fall -26.3% (vs 25.6% / -21.1% at 10); 2023+ 39.8% / -16.9% vs 34.4% / -14.2%. The number of stocks is a risk dial, not an edge; no size passes the bar.
