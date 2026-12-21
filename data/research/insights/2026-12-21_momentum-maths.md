---
title: Better momentum with maths - regression, acceleration, 52-week high, crash brake - none beats plain momentum
date: 2026-12-21
status: Failed; nothing adopted
tags: momentum, residual momentum, acceleration, 52-week high, volatility scaling, out of sample
takeaway: Four published ideas, written down before testing, all fail to beat plain momentum on NSE. Residual momentum (stock's own drive after removing the market) qualified on 2016-2026 (26.4% a year, worst fall -35% vs 26.9% / -37%) but on 2006-2015 it made 6.1% vs 17.4%. From 2008 on, the fair part of that check, it was about level with plain momentum with a deeper fall. Plain momentum with half in gold is still the best price-only system.
source: data/tune/giant/PLAN2.md (written first), canslim/studies/giant/test2.py, data/tune/giant/result2.txt
---
| 2016 to 1 Oct 2026, 20 stocks, monthly, 0.3% a side | a year | worst fall | 2016-19 | 2020-22 | 2023+ |
|---|---|---|---|---|---|
| Nifty 500 + dividends | 13.0% | -38.2 | 11.4 | 17.6 | 11.0 |
| G0 plain momentum | 26.9% | -36.7 | 11.4 | 47.0 | 29.7 |
| R1 residual momentum (regression on the Nifty 500) | 26.4% | -35.4 | 15.0 | 35.5 | 32.3 |
| A1 acceleration (trend bending upward) | 23.4% | -36.7 | 10.0 | 39.5 | 26.3 |
| H1 near the 52-week high | 13.6% | -43.2 | 4.0 | 24.5 | 15.7 |
| V1 plain momentum with a crash brake | 23.2% | -37.8 | 10.8 | 35.5 | 27.8 |
| G0 with half in gold (for reference) | 23.2% | -21.3 | 12.2 | 29.1 | 31.1 |

**The one check (R1, 2006-2015):** 6.1% a year, worst fall -81% vs plain momentum 17.4%, -78% and the Nifty 500 12.0%. Failed, also at double cost and a day late.
**Caveat:** NSE files start in 2005 and R1 needs about 2.5 years of returns (beta over 504 sessions, then 12 months of residuals), so it held few or no stocks in most of 2006-07, when plain momentum made 112%. From 2008 on R1 and G0 were level (2008-09 -35 vs -35, 2010-12 9 vs 8, 2013-15 28 vs 26), so R1 is no better, only different.

**What it says:** the edge in Indian momentum is in plain "what went up most"; filters that look clever on paper (US studies) cut returns here. The crash problem is solved better by holding gold beside it than by any stock-picking maths.
