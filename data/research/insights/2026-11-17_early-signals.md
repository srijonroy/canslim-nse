---
title: Early-signal tournament: spotting future leaders before CAN SLIM can buy them
date: 2026-11-17
status: Tested, not adopted
tags: early entry, episodic pivot, earnings gap, RS line, contraction, promoter buying
takeaway: 2016-19 / 2020-22, signals vs a random liquid stock not on the list. baseline (3% random sample): 6m -4.6/-1.3%, doubled 5.2/16.7%, joins 1.4/1.5%; EP earnings gap-up: 6m -1.6/4.3%, doubled 4.4/17.2%, joins 4.4/2.9%; EP after a quiet stretch: 6m -5.4/9.3%, doubled 0.0/10.8%, joins 4.5/4.1%; RS line leads price: 6m -3.1/-1.0%, doubled 5.8/20.0%, joins 3.4/4.6%; Contraction near the high: 6m -2.9/-5.4%, doubled 4.8/21.0%, joins 4.8/3.0%; Promoter market buy: 6m -3.9/1.2%, doubled 3.6/30.3%, joins 0.7/3.2%. no early signal passes the bar.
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
| baseline (3% random sample) | 16-19 | 9171 | 1834 | -2.1 | -4.6 | -10.3 | -3.4 | 5.2 | 64.2 | 1.4 | False |
| baseline (3% random sample) | 20-22 | 11866 | 2966 | -2.0 | -1.3 | -0.7 | 12.7 | 16.7 | 61.9 | 1.5 | False |
| baseline (3% random sample) | 2023+ | 26293 | 6573 | -1.8 | -3.0 | -6.7 | 4.6 | 12.0 | 62.9 | 1.5 | False |
| EP earnings gap-up | 16-19 | 45 | 11 | 0.1 | -1.6 | -4.0 | -2.5 | 4.4 | 51.1 | 4.4 | False |
| EP earnings gap-up | 20-22 | 174 | 58 | 1.4 | 4.3 | 6.4 | 16.5 | 17.2 | 51.7 | 2.9 | False |
| EP earnings gap-up | 2023+ | 419 | 105 | 3.7 | 2.6 | 0.4 | 15.0 | 15.3 | 51.7 | 5.0 | False |
| EP after a quiet stretch | 16-19 | 22 | 6 | -1.7 | -5.4 | -4.7 | -5.5 | 0.0 | 68.2 | 4.5 | False |
| EP after a quiet stretch | 20-22 | 74 | 25 | 3.3 | 9.3 | 4.3 | 11.2 | 10.8 | 48.6 | 4.1 | False |
| EP after a quiet stretch | 2023+ | 203 | 51 | 4.3 | 1.8 | -1.0 | 10.3 | 13.8 | 45.4 | 3.4 | False |
| RS line leads price | 16-19 | 468 | 117 | -2.5 | -3.1 | -3.1 | 1.5 | 5.8 | 59.2 | 3.4 | False |
| RS line leads price | 20-22 | 901 | 225 | -2.3 | -1.0 | -0.2 | 14.1 | 20.0 | 62.7 | 4.6 | False |
| RS line leads price | 2023+ | 1496 | 374 | -2.0 | -2.2 | -8.4 | 5.0 | 15.1 | 61.9 | 3.9 | False |
| Contraction near the high | 16-19 | 42 | 10 | -3.1 | -2.9 | -11.2 | 10.7 | 4.8 | 64.3 | 4.8 | False |
| Contraction near the high | 20-22 | 100 | 33 | -6.2 | -5.4 | -4.0 | 17.9 | 21.0 | 57.0 | 3.0 | False |
| Contraction near the high | 2023+ | 70 | 18 | 0.5 | 1.5 | -0.8 | 17.4 | 17.5 | 59.6 | 0.0 | False |
| Promoter market buy | 16-19 | 303 | 76 | -0.4 | -3.9 | -7.4 | -2.7 | 3.6 | 62.7 | 0.7 | False |
| Promoter market buy | 20-22 | 346 | 115 | 0.1 | 1.2 | 6.7 | 26.2 | 30.3 | 54.0 | 3.2 | False |
| Promoter market buy | 2023+ | 368 | 92 | -1.0 | -1.2 | -10.1 | 5.5 | 16.3 | 58.3 | 1.4 | False |

**Decision.** no early signal passes the bar
