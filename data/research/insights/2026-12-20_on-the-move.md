---
title: On the move: a lookout for stocks that have started performing
date: 2026-12-20
status: Running as a page of its own, not as picks
tags: scanner, momentum, early signals, watchlist
takeaway: The list saw 97-99% of the stocks that doubled within a year since 2016, typically when they were up about 30% with a further 82% to come. As a buying list it just missed its bar: 27% of its 25 strongest rose 50%+ within six months in 2023-26 against 18% of all liquid stocks (28% against 20% in 2006-15). Use it to choose what to read about, not what to buy.
source: canslim/movers.py, canslim/studies/movers/test.py, data/tune/movers/ (PLAN.md was written before the first result)
---
**Rule.** A run starts on the first close above the 50-day average while the stock is also gaining on the Nifty 500, and ends after 5 closes in a row below the average. Listed after 3 weeks, for up to a year, if it is 10%+ ahead of the index and the average is rising.

| Best 25, weekly lists | rose 50%+ in 6 months | all liquid stocks | typical 6-month return | all liquid stocks |
|---|---|---|---|---|
| 2016-22 (order chosen here) | 23.2% | 15.2% | 5.4% | 1.9% |
| 2023 to Oct 2026 | 27.2% | 18.2% | 6.0% | 7.1% |
| 2006-15 | 27.8% | 19.9% | 5.0% | 0.5% |

Bar: 1.5 times as often in both checks, and a better typical return. 1.49x and 1.40x: failed. The rule was not changed afterwards.

**Big winners (doubled within a year of a low), whole list.** Seen at some point: 97% (2016-22), 99% (2023-26), 90% (2006-15). Seen before they were up 50%: 69%, 87%, 57%. The 25 strongest alone saw only about half of them, so the page shows the whole list.

**Weak spots.** The list holds 60 to 260 stocks, and most never become big winners. Nearly any stock that doubles must pass this rule at some point, so a high catch rate is partly built in.
