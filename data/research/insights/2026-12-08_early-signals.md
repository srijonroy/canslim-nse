---
title: Early-signal tournament: spotting future leaders before CAN SLIM can buy them
date: 2026-12-08
status: Tested, not adopted
tags: early entry, episodic pivot, earnings gap, RS line, contraction, promoter buying
takeaway: 2016-19 / 2020-22, signals vs a random liquid stock not on the list. baseline (3% random sample): 6m -4.8/-2.1%, doubled 5.4/16.9%, joins 1.7/2.0%; EP earnings gap-up: 6m -1.1/4.3%, doubled 4.3/17.1%, joins 2.2/2.3%; EP after a quiet stretch: 6m -2.7/9.3%, doubled 0.0/10.8%, joins 0.0/2.7%; RS line leads price: 6m -2.9/-0.8%, doubled 6.3/20.6%, joins 2.9/4.8%; Contraction near the high: 6m -4.4/-4.7%, doubled 5.3/18.6%, joins 2.6/3.1%; Promoter market buy: 6m -3.9/1.1%, doubled 3.6/30.3%, joins 0.7/3.5%. no early signal passes the bar.
source: canslim/experiments/early_signals.py, data/tune/early-signals/results.csv
---
**Question.** The system buys after a big move. Which signal - an earnings gap-up, the RS line leading price, a volatility contraction near the high, or promoters buying - picks out future leaders before they qualify?

**Method.** signal at a day's close, measured from the next open; liquid universe; not on the CAN SLIM list):
  EP              earnings gap-up ("episodic pivot"): on the result day or the session after (NSE-checked result
                  dates), the stock opens 3%+ above the previous close, closes 7%+ up, on volume >= 3x its 50-day avg
  EP after quiet  the same, after a quiet stretch: the 60 sessions before had a high-to-low range of <= 35%
  RS line leads   price / Nifty 500 makes a new 52-week high while the price is still 5%+ below its own 52-week high
                  (first in 20 sessions)
  Contraction     10-day average daily range <= half the 100-day average, trend template, within 15% of the high
                  (first in 20 sessions) - a continuous version of the contraction the user sees on charts
  Promoter buy    first promoter / promoter-group open-market purchase after 90 days without one (SEBI PIT, 2016+)
Baseline: a 3% random sample of liquid stock-days not on the list.
Yardstick: median return 6 months later minus Nifty 500; % doubling within 12 months; % hitting -8% before +20%;
% joining the CAN SLIM list within 63 sessions.

| group | period | events | events/yr | median 3m excess % | median 6m excess % | median 12m excess % | mean 12m excess % | doubled in 12m % | -8% before +20% % | joins list in 3m % | passes bar |
|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline (3% random sample) | 16-19 | 8938 | 1788 | -2.7 | -4.8 | -10.5 | -3.2 | 5.4 | 66.6 | 1.7 | False |
| baseline (3% random sample) | 20-22 | 11771 | 2943 | -2.0 | -2.1 | -0.5 | 12.6 | 16.9 | 61.3 | 2.0 | False |
| baseline (3% random sample) | 2023+ | 26858 | 6714 | -1.5 | -2.9 | -6.4 | 4.9 | 11.7 | 63.1 | 1.7 | False |
| EP earnings gap-up | 16-19 | 46 | 12 | 0.4 | -1.1 | -0.4 | -0.9 | 4.3 | 50.0 | 2.2 | False |
| EP earnings gap-up | 20-22 | 175 | 58 | 1.0 | 4.3 | 5.7 | 16.1 | 17.1 | 51.4 | 2.3 | False |
| EP earnings gap-up | 2023+ | 426 | 106 | 3.7 | 1.8 | 0.3 | 14.1 | 15.7 | 53.6 | 4.9 | False |
| EP after a quiet stretch | 16-19 | 23 | 6 | -1.5 | -2.7 | -0.7 | -2.1 | 0.0 | 65.2 | 0.0 | False |
| EP after a quiet stretch | 20-22 | 74 | 25 | 1.7 | 9.3 | 3.0 | 10.9 | 10.8 | 47.3 | 2.7 | False |
| EP after a quiet stretch | 2023+ | 208 | 52 | 4.3 | 1.7 | -1.1 | 9.8 | 13.8 | 47.1 | 4.3 | False |
| RS line leads price | 16-19 | 478 | 120 | -2.2 | -2.9 | -3.1 | 2.2 | 6.3 | 59.0 | 2.9 | False |
| RS line leads price | 20-22 | 921 | 230 | -2.3 | -0.8 | 0.7 | 15.0 | 20.6 | 63.0 | 4.8 | False |
| RS line leads price | 2023+ | 1552 | 388 | -1.9 | -1.6 | -8.7 | 4.8 | 15.0 | 61.8 | 3.5 | False |
| Contraction near the high | 16-19 | 38 | 10 | -4.6 | -4.4 | -11.2 | 11.3 | 5.3 | 65.8 | 2.6 | False |
| Contraction near the high | 20-22 | 97 | 32 | -6.9 | -4.7 | -4.5 | 18.3 | 18.6 | 58.8 | 3.1 | False |
| Contraction near the high | 2023+ | 81 | 20 | 0.9 | 0.8 | -0.8 | 17.3 | 17.5 | 60.3 | 1.2 | False |
| Promoter market buy | 16-19 | 305 | 76 | -0.4 | -3.9 | -7.4 | -2.5 | 3.6 | 62.6 | 0.7 | False |
| Promoter market buy | 20-22 | 347 | 116 | -0.0 | 1.1 | 5.0 | 25.7 | 30.3 | 53.9 | 3.5 | False |
| Promoter market buy | 2023+ | 367 | 92 | -1.1 | -1.3 | -9.9 | 5.4 | 16.0 | 60.0 | 1.6 | False |

**Decision.** no early signal passes the bar
