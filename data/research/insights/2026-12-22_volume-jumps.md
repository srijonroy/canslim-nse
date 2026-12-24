---
title: Catching a stock on the day it jumps on heavy volume (Azad Engineering)
date: 2026-12-22
status: Not adopted as a buying rule; shown as a lookout on On the move
tags: momentum, volume, breakout, early signals
takeaway: Buying every stock that rises 5%+ on 3x volume in an uptrend did about the same as buying any other rising stock: the typical one was 2-3% behind the Nifty 500 after 3 months in every period. In 2023-26, 24% of them rose 50%+ within six months against 20% of other rising stocks. Jumps far below the 52-week high did clearly worse. Useful to see the same evening, not a reason to buy.
source: canslim/studies/volume_jump/test.py, data/tune/volume-jump/ (PLAN.md was written before the test)
---
Return against the Nifty 500 from the next open, typical (median) stock:

| | jumps | 3 months later | 50%+ within 6 months | other rising stocks, 3 months | 50%+ within 6 months |
|---|---|---|---|---|---|
| 2016-19 | 1,217 | -2.9% | 12.9% | -1.6% | 10.5% |
| 2020-22 | 2,633 | -2.1% | 21.8% | -1.7% | 20.4% |
| 2023-26 | 5,258 | -1.8% | 23.8% | -1.3% | 20.2% |

Azad Engineering jumped on 21 Dec 2026: +5.3% on 4x volume. The CAN SLIM rules reject it: quarterly profit down 5%, ROE 9%, margin lower. It was on the 200-day touch list from 18 November as a pullback, at about Rs 2,319 (Rs 2,870 on 22 December).

**200-day touch first, then the jump** (`touch.py`, PLAN2.md; what Azad did): worse. Three months later the typical one was behind the Nifty 500 by 3.6%, 2.2% and 4.4% in the three periods (other rising stocks: 1.9%, 1.0%, 2.5%). Not a buy signal.
