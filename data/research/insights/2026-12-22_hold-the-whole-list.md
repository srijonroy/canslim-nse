---
title: Holding every stock on the list instead of at most 10
date: 2026-12-22
status: Not adopted; shown beside the main paper portfolio
tags: portfolio, slots, list, position size
takeaway: Buying every stock on the list, with new money when the cash runs out, made 16.8% a year since 2016 against 20.4% for the old limit of 10 stocks, with about the same worst fall (-24.9% against -26.1%). It holds up to 19 stocks, because a stock that leaves the list is kept until a sell rule fires.
source: canslim/studies/follow_list/test.py (runs the paper portfolio's own code)
---
| 2016 to Dec 2026, idle cash earns nothing | a year | 2016-19 | 2020-22 | 2023 on | 2026 | worst fall |
|---|---|---|---|---|---|---|
| At most 10 stocks (our system) | 20.4% | 6.7% | 29.0% | 29.0% | 34.6% | -26.1% |
| Whole list, buys only in an uptrend | 16.8% | 6.4% | 22.0% | 23.9% | 29.0% | -24.9% |
| Whole list, buys in corrections too | 17.0% | 6.7% | 19.1% | 26.4% | 25.1% | -28.2% |

Returns are time-weighted: money added later is not counted as profit. The Paper portfolio page shows both versions from 30 Sep 2026.
