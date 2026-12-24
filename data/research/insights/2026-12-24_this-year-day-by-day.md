---
title: 2026 from 1 January, day by day
date: 2026-12-24
status: In the app (Paper portfolio, "This year"); a replay, the forward record still has to prove it
tags: backtest, 2026, sell rule, hindsight
takeaway: Started with Rs 10 lakh in cash on 1 January 2026, our 10-stock system stands at Rs 13.16 lakh on 23 December (+31.6%) by the app's own rules and data, against 0.0% for the Nifty 500, with a worst fall of -7.4%. CUPID made Rs 2.12 lakh of the Rs 3.16 lakh; had it never been bought, the year would be +9.5%. A separate test on NSE's files gives +24.2%.
source: canslim/thisyear.py (app), canslim/studies/recheck/this_year.py (separate test, own code)
---
**The app's version.** January to September from the daily backtest data, then the app's own scans. On the 55 days both exist, they list the same stocks in the same order. 68 buys, 59 sold, 22 of those at a profit. The sold stocks lost Rs 48,244 together; the 9 still held are Rs 3,63,958 up.

**The separate test**, 1 Jan to 23 Dec 2026, after 0.3% costs a side, before tax:

| | Result | Worst fall | Without CUPID |
|---|---|---|---|
| Sell after 3 scans off (now) | +24.2% | -7.4% | +9.7% |
| Sell at the first scan off the list | +20.3% | -6.9% | +17.5% |
| Picks + gap-ups + gold, 3 scans off (now) | +21.8% | -16.1% | +0.5% |
| Picks + gap-ups + gold, first scan off | +12.7% | -16.2% | +13.6% |
| Nifty 500 | 0.0% | -14.8% | |

**Why two results.** The market signal counts trading volume. The app adds up the stocks it follows, the separate test all NSE stocks, and that changes the signal on 29 days of 2026. With the app's signal the separate test gives +28.0%.

**RPEL if sold at the first scan off:** 19 Jun at 1,171.9 to 3 Aug at 1,215 (+3.1%); 1 Sep at 1,798 to 16 Sep at 1,648 (-8.9%); 4 Nov at 1,726 to 22 Dec at 1,841 (+6.0%). The jump of 23 December is then missed.

**Over 2016-26** (separate test): 21.4% a year / worst fall -24.8% with today's rule, 18.3% / -21.5% selling at the first scan off.

**Not proof.** The rules were chosen with these years in view, and this run had no pass mark written beforehand.
