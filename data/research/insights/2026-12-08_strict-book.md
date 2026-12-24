---
title: Strict O'Neil vs the live system: what each departure costs
date: 2026-12-08
status: Tested, not adopted
tags: CAN SLIM, book, EPS, bases, breakouts, stop-loss, profit-taking
takeaway: Live system 2016-22: 23.8% a year, Sharpe 1.21, worst drop -20.6%. Strict book version: 6.5%, Sharpe 0.38, worst drop -3.0% (2023+: 33.5% vs 6.0%). No single return to the book passes the bar.
source: canslim/experiments/strict_book.py, data/tune/strict-book/results.csv
---
**Correction, 2026-12-19: rows 1 to 3 and the strict rows below are wrong.** This rerun read weekly EPS data in a daily test. Correct figures: 2026-12-19_by-the-book.md. The conclusion is the same.

**Question.** The live system departs from the book in several places (profit instead of EPS, softer A and sales rules, a trend template, no base breakouts, no stop-loss, no profit-taking). What does each departure cost or gain, and how does a strict book version do?

**Method.** Same data, dates and costs as every test. One variant per departure, each changed alone from the live system, then the strict book version with all of them, and the strict entry with the live exit. Book thresholds fixed before running (see canslim/experiments/strict_book.py).

**Decision bar (fixed before running).** Sharpe at least 0.03 higher than the current system in BOTH halves of 2016-22 (2016-19, 2020-22), worst drop no more than 3 points deeper, and the large-cap-only Sharpe not lower.

**Each change on its own, 2016-22** (vs live):

- 1 EPS instead of profit (C and A): 8.5% / Sharpe 0.27 / DD -13.0 (2023+ -4.3%)
- 2 book A: EPS +25% each of 3 yrs, ROE 17: 5.1% / Sharpe -0.22 / DD -4.9 (2023+ 0.2%)
- 3 book sales: +25% or 3-qtr acceleration: 9.3% / Sharpe 0.44 / DD -9.1 (2023+ 2.5%)
- 4 drop the trend template: 23.9% / Sharpe 1.15 / DD -26.5 (2023+ 37.1%)
- 5 buy only on base breakouts on volume: 7.5% / Sharpe 0.51 / DD -2.5 (2023+ 7.6%)
- 6 8% stop-loss: 23.8% / Sharpe 1.21 / DD -20.6 (2023+ 33.5%)
- 7 book sells: +20% profit, 8-week rule, no rank exit: 18.9% / Sharpe 0.82 / DD -23.6 (2023+ 24.7%)
- 6+7 book sells together (stop + profit rule), live entry: 18.9% / Sharpe 0.82 / DD -23.6 (2023+ 24.7%)
- 5b base breakouts, lenient reading: 14.4% / Sharpe 0.97 / DD -12.0 (2023+ 13.3%)
- STRICT BOOK (all of the above): 6.5% / Sharpe 0.38 / DD -3.0 (2023+ 6.0%)
- strict book entry, live exit: 5.9% / Sharpe -0.31 / DD -0.7 (2023+ 6.0%)
- BOOK, lenient breakouts: 7.7% / Sharpe 0.72 / DD -3.0 (2023+ 5.1%)

| period | variant | CAGR % | Sharpe | maxDD % | invested % | trades/yr | big Sharpe | Sharpe 16-19 | CAGR 16-19 | Sharpe 20-22 | CAGR 20-22 | passes bar |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2016-22 | live system | 23.8 | 1.21 | -20.6 | 47.0 | 45.0 | -0.04 | 0.81 | 16.3 | 1.65 | 34.4 | False |
| 2023+ | live system | 33.5 | 1.39 | -16.1 | 65.0 | 63.0 | 1.33 |  |  |  |  | False |
| 2016-22 | 1 EPS instead of profit (C and A) | 8.5 | 0.27 | -13.0 | 20.0 | 167.0 | -0.15 | -0.63 | 1.6 | 1.05 | 18.3 | False |
| 2023+ | 1 EPS instead of profit (C and A) | -4.3 | -0.73 | -35.2 | 30.0 | 254.0 | -0.15 |  |  |  |  | False |
| 2016-22 | 2 book A: EPS +25% each of 3 yrs, ROE 17 | 5.1 | -0.22 | -4.9 | 6.0 | 47.0 | -0.37 | -0.12 | 5.6 | -0.35 | 4.6 | False |
| 2023+ | 2 book A: EPS +25% each of 3 yrs, ROE 17 | 0.2 | -0.97 | -12.1 | 12.0 | 104.0 | -0.95 |  |  |  |  | False |
| 2016-22 | 3 book sales: +25% or 3-qtr acceleration | 9.3 | 0.44 | -9.1 | 13.0 | 111.0 | -0.02 | 0.28 | 7.4 | 0.58 | 11.7 | False |
| 2023+ | 3 book sales: +25% or 3-qtr acceleration | 2.5 | -0.31 | -18.7 | 23.0 | 195.0 | 0.05 |  |  |  |  | False |
| 2016-22 | 4 drop the trend template | 23.9 | 1.15 | -26.5 | 53.0 | 47.0 | -0.05 | 0.65 | 14.8 | 1.71 | 37.0 | False |
| 2023+ | 4 drop the trend template | 37.1 | 1.54 | -16.2 | 69.0 | 59.0 | 1.85 |  |  |  |  | False |
| 2016-22 | 5 buy only on base breakouts on volume | 7.5 | 0.51 | -2.5 | 2.0 | 2.0 | -0.28 | -0.81 | 5.1 | 1.11 | 10.6 | False |
| 2023+ | 5 buy only on base breakouts on volume | 7.6 | 0.61 | -2.6 | 3.0 | 3.0 | 0.35 |  |  |  |  | False |
| 2016-22 | 6 8% stop-loss | 23.8 | 1.21 | -20.6 | 47.0 | 45.0 | -0.04 | 0.81 | 16.3 | 1.65 | 34.4 | False |
| 2023+ | 6 8% stop-loss | 33.5 | 1.39 | -16.1 | 65.0 | 63.0 | 1.33 |  |  |  |  | False |
| 2016-22 | 7 book sells: +20% profit, 8-week rule, no rank exit | 18.9 | 0.82 | -23.6 | 59.0 | 43.0 | -0.39 | 0.81 | 16.6 | 0.84 | 21.9 | False |
| 2023+ | 7 book sells: +20% profit, 8-week rule, no rank exit | 24.7 | 1.03 | -22.2 | 68.0 | 51.0 | 1.44 |  |  |  |  | False |
| 2016-22 | 6+7 book sells together (stop + profit rule), live entry | 18.9 | 0.82 | -23.6 | 59.0 | 43.0 | -0.39 | 0.81 | 16.6 | 0.84 | 21.9 | False |
| 2023+ | 6+7 book sells together (stop + profit rule), live entry | 24.7 | 1.03 | -22.2 | 68.0 | 51.0 | 1.44 |  |  |  |  | False |
| 2016-22 | 5b base breakouts, lenient reading | 14.4 | 0.97 | -12.0 | 18.0 | 14.0 | 0.24 | 0.6 | 9.9 | 1.33 | 20.5 | False |
| 2023+ | 5b base breakouts, lenient reading | 13.3 | 0.72 | -9.3 | 20.0 | 18.0 | 0.97 |  |  |  |  | False |
| 2016-22 | STRICT BOOK (all of the above) | 6.5 | 0.38 | -3.0 | 0.0 | 0.0 |  |  | 6.0 | 0.59 | 7.3 | False |
| 2023+ | STRICT BOOK (all of the above) | 6.0 |  | 0.0 | 0.0 |  |  |  |  |  |  | False |
| 2016-22 | strict book entry, live exit | 5.9 | -0.31 | -0.7 | 0.0 | 0.0 |  |  | 6.0 | -0.47 | 5.8 | False |
| 2023+ | strict book entry, live exit | 6.0 |  | 0.0 | 0.0 |  |  |  |  |  |  | False |
| 2016-22 | BOOK, lenient breakouts | 7.7 | 0.72 | -3.0 | 1.0 | 1.0 |  | 0.93 | 7.7 | 0.57 | 7.6 | False |
| 2023+ | BOOK, lenient breakouts | 5.1 | -0.43 | -2.6 | 2.0 | 2.0 | -0.31 |  |  |  |  | False |

**Decision.** no variant passes the bar
