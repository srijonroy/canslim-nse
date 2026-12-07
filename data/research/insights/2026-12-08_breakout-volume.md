---
title: Buy CAN SLIM stocks on a consolidation breakout with big volume (daily)
date: 2026-12-08
status: Tested, not adopted
tags: entry, breakout, volume
takeaway: Not adopted. Buying CAN SLIM stocks only on a base breakout with big volume leaves most money idle (8-22% invested, 6-11% a year 2016-22) because qualifying breakouts are rare; the falls are tiny (-5 to -16%). Normal buying with breakout stocks first is about neutral: 23.1-23.2% vs 23.8% (2016-22), 34.6-34.9% vs 33.5% (2023+). Earlier weekly tests (voltest, strict-book, vcp) were biased against breakouts; this daily test reaches the same verdict.
source: canslim/experiments/breakout_volume.py, data/tune/breakout-volume/results.csv
---
**Question.** Does waiting for a base breakout on heavy volume improve the live system now that the backtest is daily?

**Method.** Daily build; live rules, 10 stocks, sell after 3 failing scans, 8% stop, market filter, 0.3% cost each side. A breakout stays buyable for 5 sessions while the close is within 5% above the pivot.

**Decision bar (fixed before running).** Sharpe at least 0.03 higher than the current system in BOTH halves of 2016-22 (2016-19, 2020-22), worst drop no more than 3 points deeper, and the large-cap-only Sharpe not lower.

| period | variant | CAGR % | Sharpe | maxDD % | invested % | trades/yr | big Sharpe | Sharpe 16-19 | CAGR 16-19 | Sharpe 20-22 | CAGR 20-22 | passes bar |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2016-22 | live (no breakout rule) | 23.8 | 1.21 | -20.6 | 47.0 | 45.0 | -0.04 | 0.81 | 16.3 | 1.65 | 34.4 | False |
| 2023+ | live (no breakout rule) | 33.5 | 1.39 | -16.1 | 65.0 | 63.0 | 1.33 |  |  |  |  | False |
| 2016-22 | only on breakout: flat base 5 wk, <=15% deep, vol 1.5x | 8.9 | 0.47 | -6.4 | 13.0 | 11.0 | 0.14 | 0.16 | 6.7 | 0.73 | 11.6 | False |
| 2023+ | only on breakout: flat base 5 wk, <=15% deep, vol 1.5x | 11.9 | 0.84 | -6.0 | 19.0 | 19.0 | 0.78 |  |  |  |  | False |
| 2016-22 | only on breakout: flat base 5 wk, <=15% deep, vol 2.5x | 7.3 | 0.27 | -5.4 | 8.0 | 6.0 | 0.24 | -0.45 | 4.8 | 0.68 | 10.5 | False |
| 2023+ | only on breakout: flat base 5 wk, <=15% deep, vol 2.5x | 9.6 | 0.72 | -4.6 | 10.0 | 11.0 | 0.26 |  |  |  |  | False |
| 2016-22 | only on breakout: base 7 wk, <=25% deep, vol 1.5x | 10.7 | 0.53 | -11.3 | 22.0 | 18.0 | -0.08 | 0.2 | 7.3 | 0.82 | 15.1 | False |
| 2023+ | only on breakout: base 7 wk, <=25% deep, vol 1.5x | 22.0 | 1.57 | -10.1 | 32.0 | 28.0 | 1.21 |  |  |  |  | False |
| 2016-22 | only on breakout: base 7 wk, <=25% deep, vol 2.5x | 10.0 | 0.53 | -9.2 | 16.0 | 13.0 | 0.19 | 0.12 | 6.7 | 0.89 | 14.3 | False |
| 2023+ | only on breakout: base 7 wk, <=25% deep, vol 2.5x | 17.6 | 1.36 | -8.0 | 22.0 | 18.0 | 1.01 |  |  |  |  | False |
| 2016-22 | only on breakout: cup-like 12 wk, <=35% deep, vol 1.5x | 6.4 | 0.05 | -15.3 | 20.0 | 17.0 | -0.11 | -0.02 | 5.9 | 0.11 | 7.1 | False |
| 2023+ | only on breakout: cup-like 12 wk, <=35% deep, vol 1.5x | 17.9 | 1.07 | -9.9 | 33.0 | 28.0 | 1.0 |  |  |  |  | False |
| 2016-22 | only on breakout: cup-like 12 wk, <=35% deep, vol 2.5x | 7.1 | 0.16 | -16.0 | 15.0 | 12.0 | 0.08 | -0.02 | 5.9 | 0.31 | 8.7 | False |
| 2023+ | only on breakout: cup-like 12 wk, <=35% deep, vol 2.5x | 15.1 | 0.98 | -9.4 | 24.0 | 20.0 | 0.89 |  |  |  |  | False |
| 2016-22 | live, breakouts first: base 7 wk, vol 1.5x | 23.1 | 1.15 | -20.6 | 47.0 | 46.0 | -0.04 | 0.81 | 16.3 | 1.53 | 32.4 | False |
| 2023+ | live, breakouts first: base 7 wk, vol 1.5x | 34.6 | 1.48 | -15.4 | 65.0 | 66.0 | 1.33 |  |  |  |  | False |
| 2016-22 | live, breakouts first: base 7 wk, vol 2.5x | 23.2 | 1.16 | -20.6 | 47.0 | 46.0 | -0.04 | 0.81 | 16.3 | 1.55 | 32.7 | False |
| 2023+ | live, breakouts first: base 7 wk, vol 2.5x | 34.9 | 1.46 | -15.5 | 65.0 | 64.0 | 1.33 |  |  |  |  | False |

**Decision.** No variant passes the bar.

Not adopted. Buying CAN SLIM stocks only on a base breakout with big volume leaves most money idle (8-22% invested, 6-11% a year 2016-22) because qualifying breakouts are rare; the falls are tiny (-5 to -16%). Normal buying with breakout stocks first is about neutral: 23.1-23.2% vs 23.8% (2016-22), 34.6-34.9% vs 33.5% (2023+). Earlier weekly tests (voltest, strict-book, vcp) were biased against breakouts; this daily test reaches the same verdict.
