---
title: Recent listings: 3-year growth from annual results, ROE on average equity
date: 2026-12-09
status: Tested, not adopted
tags: recent listings, IPO, ROE, 3-year growth, data
takeaway: no variant passes the bar
source: canslim/experiments/recent_listings.py, data/tune/recent-listings/results.csv
---
**Question.** Aditya Infotech was kept off the list by a blank 3-year growth (too few quarters) and a 19.6% ROE inflated by its IPO money. Do the two calculation fixes improve the system?

**Method.** (the rules and thresholds are unchanged; only how two inputs are calculated):
  A  3-year growth falls back to annual profit (latest FY / FY three years earlier), known 60 days after FY end,
     only where the quarterly value is blank
  B  ROE on average equity (previous FY-end and this FY-end), known 60 days after FY end, as now
  A+B both
Daily build, live config (data/tune/final.json). Standard bar against the live system.

**Decision bar (fixed before running).** Sharpe at least 0.03 higher than the current system in BOTH halves of 2016-22 (2016-19, 2020-22), worst drop no more than 3 points deeper, and the large-cap-only Sharpe not lower.

| period | variant | CAGR % | Sharpe | maxDD % | invested % | trades/yr | big Sharpe | Sharpe 16-19 | CAGR 16-19 | Sharpe 20-22 | CAGR 20-22 | passes bar |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2016-22 | live system | 23.8 | 1.21 | -20.6 | 47.0 | 45.0 | -0.04 | 0.81 | 16.3 | 1.65 | 34.4 | False |
| 2023+ | live system | 33.5 | 1.39 | -16.1 | 65.0 | 63.0 | 1.33 |  |  |  |  | False |
| 2016-22 | A: 3-year growth from annual results when quarters are short | 25.9 | 1.28 | -21.4 | 50.0 | 49.0 | -0.12 | 0.72 | 15.2 | 1.92 | 41.4 | False |
| 2023+ | A: 3-year growth from annual results when quarters are short | 34.7 | 1.42 | -17.0 | 66.0 | 67.0 | 1.37 |  |  |  |  | False |
| 2016-22 | B: ROE on average equity | 23.9 | 1.11 | -22.8 | 55.0 | 55.0 | -0.15 | 0.78 | 16.3 | 1.46 | 34.1 | False |
| 2023+ | B: ROE on average equity | 28.8 | 1.13 | -16.8 | 66.0 | 67.0 | 1.25 |  |  |  |  | False |
| 2016-22 | A+B | 25.1 | 1.14 | -24.8 | 57.0 | 57.0 | -0.2 | 0.67 | 14.9 | 1.65 | 39.5 | False |
| 2023+ | A+B | 35.9 | 1.45 | -17.6 | 68.0 | 64.0 | 1.1 |  |  |  |  | False |

**Decision.** no variant passes the bar
