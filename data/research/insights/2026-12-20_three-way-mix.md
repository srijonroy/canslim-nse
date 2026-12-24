---
title: A third each in momentum stocks, gold and US technology
date: 2026-12-20
status: Running as a separate paper portfolio
tags: momentum, gold, US stocks, Nasdaq, diversification, out of sample
takeaway: Passed every bar written beforehand. With the live code 22.5% a year from 2016 to 1 Oct 2026 (worst fall -22%) and 15.3% in 2006-2015 (-41%), against 13.0% / -38% and 12.0% / -64% for the Nifty 500 with dividends. About 22% after tax (estimate). The lead over momentum + gold is small (about 1 point), and gold and the Nasdaq are known winners of these years. Since 30 Sep 2026 it is down 7.4% while the Nifty 500 rose 9.3%.
source: canslim/studies/better_system/stack.py, stack_real.py, threeway_live.py, canslim/threeway.py, data/tune/better-system/PLAN7.md
---
**Why it could work.** It forecasts nothing. The three parts earn money for different reasons and rarely fall together; a monthly reset sells what rose and buys what fell.

| A year / worst fall, before tax | 2016 to 1 Oct 2026 | 2006-2015 |
|---|---|---|
| Nifty 500 + dividends | 13.0 / -38 | 12.0 / -64 |
| Momentum + gold, live code | 21.5 / -22 | 14.6 / -47 |
| **Three-way, live code, 1% on every transfer** | **22.5 / -22** | **15.3 / -41** |
| Momentum, Nasdaq 50 each + 50 gold futures | 31.9 / -32 | not checked |
| Momentum 100 + 50 gold futures | 32.6 / -38 | not checked |
| Momentum 75 + 75 gold futures | 28.4 / -32 | not checked |

The mixes with futures broke the -28% limit written beforehand, so only the three-way mix was checked on the older years.

**Attacks (study code 23.8 / 15.8).** Double cost 23.0 / 15.2; a day late 23.6 / 15.6; S&P 500 instead 21.5 / 13.7; without the 5 best stocks 22.1 / 14.0; **gold and US both at 8% a year 15.4 / 12.5**. All stayed ahead of the Nifty 500.

**Against the Nifty 500.** Behind it in 33% of one-year and 11% of three-year periods since 2016 (2006-2015: 42% and 26%), in no five-year period. After tax 22.1%, momentum + gold 21.4%, Nifty 500 fund 11.8% (estimates, gold and US taxed once at the end).

**Do not buy MON100 blindly.** The Nasdaq fund on the NSE cost about 23% more than it holds on 17 Dec 2026 (estimate from its NAV of 27 Nov and the index); since August the gap moved between about 4% and 29%. The paper portfolio uses QQQ, bought in the US, in rupees.

**Weak spots.** All parts had been seen in both periods, so this is not a clean out-of-sample test. The choice of gold and the Nasdaq has hindsight in it; the 8% line is the sober figure. Overseas dividend tax and account fees are not counted beyond the 1%.
