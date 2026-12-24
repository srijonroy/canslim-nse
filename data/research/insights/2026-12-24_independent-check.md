---
title: The main findings checked again from scratch
date: 2026-12-24
status: Confirmed; one fault found in the price data, fix waiting for a yes
tags: backtest, audit, NSE prices, delisted stocks, gap-ups, gold, splits
takeaway: A second backtest, with its own code and NSE's own price files instead of Fyers, gives 36.2% a year and a worst fall of -26.2% for picks + gap-ups + gold (we had 35.8% and -27.6%), and 21.5% / -24.2% for our system alone (20.4% / -26.1%). The live portfolios match to within 0.01%. Gold's part is solid; the gap-ups' part is likely but not certain. Splits and share consolidations are sometimes corrected wrongly in our prices (AJMERA, CCAVENUE now), which so far only reached two side pages, no picks.
source: canslim/studies/recheck/, data/tune/better-system/PLAN11.md (pass marks written before the run)
---
| 2016 to 18 Dec 2026, rebuilt | a year | 2016-19 | 2020-22 | 2023-26 | worst fall | we had |
|---|---|---|---|---|---|---|
| Our system | 21.5% | 8.6% | 26.2% | 31.9% | -24.2% | 20.4% / -26.1% |
| + gold | 31.1% | 17.3% | 28.9% | 48.0% | -20.0% | 28.2% / -20.0% |
| + gap-ups | 29.4% | 19.3% | 34.7% | 35.9% | -26.2% | 31.0% / -26.6% |
| **+ both** | **36.2%** | 27.3% | 39.4% | 42.6% | -26.2% | 35.8% / -27.6% |
| Nifty 500 | 12.3% | 10.0% | 16.1% | 11.8% | -38.3% | |

**What was different.** Prices, gold and trading days from NSE's daily files, splits from NSE's list, renamed stocks joined, Nifty 500 from niftyindices.com, all code new. Result dates come from the same NSE filings the app uses, so those were not checked again.

**Do gap-ups pick better stocks?** Yes: they beat all 200 runs with random liquid stocks bought on the same days (middle 29.0% a year, best 36.2%). **Are they better than gold alone in the empty slots?** Probably: 36.2% against 31.1%, but in 2023-26 gold alone was ahead (48.0% against 42.6%) with a shallower worst fall, and in 14.4% of reshuffled histories the gap-ups added nothing.

**Dead stocks.** With gap-ups in stocks that were later delisted allowed too: 37.9% / -26.8%, the same.

**Without its 5 best stocks** (CUPID, BSE, KPIGREEN, MAZDOCK, ANANDRATHI): 30.4% a year. Plausible range for the long-run rate: 22% to 53% a year. These years were used to build the system, so expect the low end or less.

**Corrected later on 24 Dec.** The index file used here lacked a few sessions (1 Feb 2026 among them), which gave a false uptrend. The table above is after the fix; before it, + both showed 37.9% and our system 22.4%. The dead-stock, 5-best-stocks and price-fault figures, and the 24 Dec page on four experiments, are from before the fix.

**Replayed portfolios.** All 57 scans since 30 Sep replayed with NSE's opening and closing prices: 17 of 17 and 27 of 27 trades the same, values within 0.01%. Of 657 list entries the rebuild agrees on 639; the other 18 are KRISHNADEF, which reports half-yearly (left out of the rebuild on purpose).

**The fault.** Fyers sometimes sends one uncorrected day, or a history corrected twice, around a split or bonus, and shares consolidated 10 into 1 are not corrected at all. Our code only looks for sudden falls, so the stock seems to have jumped 2 to 10 times in a day and its RS is far too high. Fourteen cases since December 2023. Now: AJMERA (RS 99, really about 46) and CCAVENUE (RS 99, really about 6). Both fail other rules, so neither was ever a pick or in a portfolio; they were on the trend-template list 5 and 24 times, and AJMERA 13 times on the On the move page. In the backtest it changes nothing that matters (37.6% against 37.9%). A fix is written and tested (`price_fix.py`): right in all 13 cases that can be checked.
