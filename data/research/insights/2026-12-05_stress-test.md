---
title: Trying to break the returns - what is left after cash, tax and the best stocks
date: 2026-12-05
status: Tested, live system unchanged
tags: evidence, stress test, tax, robustness
takeaway: 2016-22 live 25.6% a year. Idle cash at 0% -> 21.6%; after tax 21.2%; without its 5 best stocks 14.2% (11.6% after tax, the same as Nifty 50 after tax). 2023+ is sturdier: 25.8% a year after tax even without the best 5. Realistic expectation in a 2016-22-like market is about 17-19% a year after tax; the steadier strength is the smaller worst fall.
source: canslim/studies/stress_attacks1.py, stress_attacks2.py, stress_tax.py, stress_tax_minus_best.py; data/tune/stress-audit/
---
**Question.** Earlier checks (survivorship, look-ahead, circuit locks, audit) all passed. Which assumptions specific to this system could still be inflating the headline number?

**Method.** Each attack changes one thing in the live backtest (2016-22 decision years, 2023+ shown):

| Attack | 2016-22 (live 25.6%) |
|---|---|
| Idle cash earns 0% instead of 6% (only 44% invested on average) | 21.6% |
| The 5 best of 208 traded stocks never bought | 14.2% (after tax 11.6%; Nifty 50 after tax 11.5%) |
| The 10 best never bought | 11.4% |
| 40 random joint nudges of the thresholds (±20% on the distance from the high and the RS gap) | median 23.3%; 85% worse than live |
| After tax (all 483 trades held under a year, so all short-term) | 21.2% |
| Worst start month (Oct 2021, to end-2022) | -1.6% a year |
| Edge over indices of its own size | ~7 points a year (Midcap 150 in 2016-22, Microcap 250 in 2023+) |

**What held up.** 2023+ without the 5 best stocks and after tax: 25.8% a year (Nifty 50 5.1%, Midcap 150 15.3%). The 52-week-high band anywhere from 15% to 25% gives the same result. Every winner's price matches NSE's bhavcopies (differences are real splits and bonuses). Screener rewrote 0.07% of past quarterly figures in two months. Paper trading 30 Sep - 13 Nov: +6.6% vs backtest +4.2%.

**Decision.** Nothing changed. Expect about 17-19% a year after tax in a market like 2016-22. The 2016-22 lead rests on a handful of big winners; the more dependable strength is the worst fall (-21% vs -38% to -61% for the indices). The clearest remaining lever is tax: every gain is short-term.
