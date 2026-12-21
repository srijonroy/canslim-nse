---
title: Are the backtests correct? One real bug found
date: 2026-12-19
status: Bug fixed 21 Dec 2026 (unknown 3-year growth = fail); live scans and paper portfolio recomputed
tags: backtest, audit, CUPID, 3-year growth
takeaway: No peeking and no wrong prices, but the 3-year profit growth rule keeps an old figure when the new one cannot be calculated. Fixed, the live rules make 17.7% a year since 2016, not 22.9%, and 6.3% in 2026, not 43.4%. CUPID passed every day since 1 June 2026 on a figure from December 2021.
source: canslim/studies/backtest_check, data/tune/backtest-check/results.csv
---
**Question.** After the weekly-data mistake in the strict-book test: are the backtests correct?

**Checks.** (1) A backtest written from scratch from the raw files, sharing no rule or trading code with the app (only the market state is the app's). (2) All data cut off at 20 random past dates and the list recomputed: 125 picks, 0 differ, 0 market states differ. (3) 1,034 fills against NSE's daily files: none off by more than 0.5% (84 had no file). (4) The weekly-data fault looked for in every other daily test: only strict-book had it.

**The bug.** Check 1 gave 17.3% a year against the app's 23.4% on the same evening's data. `factors.fundamental_events` ends with a forward fill, so when 3-year growth cannot be calculated (quarters missing, or a loss 3 years ago) the last figure is kept without a warning. The live scan uses the same code, so the backtest-versus-live check could not see it.

**Effect (data to 18 Dec 2026, idle cash 0%).** As now 22.9% a year, 2026 43.4%, since 30 Sep 7.2%. Missing quarters fixed only: 20.0 / 16.5 / 6.0. Loss 3 years ago fixed only: 20.1 / 25.8 / 7.2. Both fixed, unknown = fail: **17.7 / 6.3 / 6.0**. Both fixed, but a loss turned into profit counts as a pass: 19.5 / 17.4 / 6.0. With gap-ups: 34.5 / 40.6 / 6.7 becomes 29.5 / 10.8 / 5.7. Nifty 500: 12.3 / 1.0 / 9.3.

**CUPID.** No quarterly results from March 2022 to September 2023 in our data, so its 3-year growth is unknown. It might pass with the missing figures. It is the only stock wrongly on the list since 30 Sep 2026 (54 scans).

**Still true.** Delays and costs on the corrected rules: results 5 sessions late 17.6, list a day late 16.3, double cost 13.8. Every earlier test used the same growth figure, so their levels are too high; the comparisons need a rerun after the fix.
