---
title: A system apart from CAN SLIM: half momentum stocks, half gold
date: 2026-12-20
status: Running as a separate paper portfolio
tags: momentum, gold, another system, out of sample, delisted stocks
takeaway: 20 strong, steady climbers plus gold, checked once a month, made 21.5% a year from 2016 to 1 Oct 2026 (worst fall -22%). On 2006-2015, years not used to choose it, it made 14.6% a year against 12.0% for the Nifty 500, with a worst fall of -47% against -64%. It is down 3.2% since 30 Sep 2026, when the Nifty 500 rose 9.3%. It uses no earnings data, so the stale 3-year growth bug cannot touch it.
source: canslim/studies/other_system/, canslim/momgold.py, data/tune/other-system/ (PLAN.md was written before the first result)
---
**Why this way.** Every earlier test used 2016-2026, so those years can no longer prove anything. NSE's daily files go back to 2005 and include stocks that later died. Six price-only systems were compared on 2016-2026; the winner was checked once on 2006-2015.

| 2016 to 1 Oct 2026, 0.3% a side, idle cash 0% | a year | worst fall | 2016-19 | 2020-22 | 2023+ |
|---|---|---|---|---|---|
| Nifty 500 + 1.3% dividends | 13.0% | -38.2% | 11.4 | 17.6 | 11.0 |
| Momentum, 20 stocks | 26.9% | -36.7% | 11.4 | 47.0 | 29.7 |
| Momentum, cash when the Nifty 500 is below its 200-day | 14.2% | -40.6% | 3.8 | 29.9 | 14.1 |
| Momentum, gold when it is below | 22.0% | -36.3% | 12.2 | 40.1 | 19.4 |
| **Half momentum, half gold** | **23.2%** | **-21.3%** | 12.2 | 29.1 | 31.1 |
| Low volatility | 11.0% | -23.3% | 11.7 | 13.5 | 8.1 |
| Buying dips | -11.2% | -74.1% | -20.1 | -10.4 | -1.2 |

| The one check, 2006-2015 | a year | worst fall |
|---|---|---|
| Nifty 500 + dividends | 12.0% | -63.8% |
| **Half momentum, half gold** | **15.2%** | **-47.3%** |
| at double cost / bought a day late | 14.4% / 14.8% | -47.3% / -46.9% |
| Half Nifty 500, half gold | 11.9% | -36.6% |
| Random stocks + gold, 30 runs | 4.8 to 8.6% | median -43.3% |

**Live code.** canslim/momgold.py ranks on the first trading day of the month (no holiday calendar needed) and buys at the next open: 21.5% a year for 2016-2026 (-22.0%) and 14.6% for 2006-2015 (-46.6%). 20 past months ranked again with the future cut off: 0 differ.

**Trying to break it** (2016-2026 / 2006-2015, a year): without its 5 best stocks 20.7 / 12.5%; 10 to 30 stocks 22.0-24.8 / 14.5-17.5%; checked 5 or 10 sessions later 22.1-22.5 / 15.8-16.3%; other ways to measure momentum 22.5-23.2 / 12.7-13.9%; dead stocks worth zero 22.6 / 14.6%.

**Weak spots.**
- It fell 47% in the 2008 crash. Momentum stocks alone fell 77%.
- Behind the Nifty 500 in 31% of one-year periods since 2016 and 45% in 2006-2015. Behind it over 2013-2015 as a whole (8.7 vs 13.5% a year).
- Gold made 28.7% a year from 2023 to Oct 2026; that will not repeat reliably. In 2013-15 it lost 7.8% a year.
- GOLDBEES starts in March 2007; that half earned nothing before then.
- A few splits are still missed in the old files (DIVISLAB 2009, CONCOR 2008, GAIL 2008). They count as losses, so they can only hurt.
- Before tax. The median stock is held about 79 sessions, so many gains are taxed as short-term.

**Data fixes made during the choosing stage**, before the 2006-2015 check: the gold fund's 1-for-100 split and several stock splits and demergers were first counted as 80-99% losses. The first choosing run had half momentum, half gold at 15.6%.

**Since 30 Sep 2026 (replay):** -3.2% to 18 Dec against +9.3% for the Nifty 500 and +7.2% for the main portfolio. Stocks made Rs 46,703, gold lost about Rs 78,000.
