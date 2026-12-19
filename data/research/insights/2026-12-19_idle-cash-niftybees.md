---
title: Idle cash in NIFTYBEES instead of earning nothing
date: 2026-12-19
status: Running as a separate experimental paper portfolio
tags: cash drag, idle cash, Nifty 50, ETF, CAN SLIM
takeaway: Parking spare cash in a Nifty 50 ETF raised the backtest from 23.2% to 29.3% a year (2016 to 7 Dec 2026) and cut the one-year periods behind the Nifty 500 from 31% to 22%. The price is the crash protection: the worst fall goes from -24% to -38%, as deep as the index itself. Return per unit of risk is the same (Sharpe 1.37 vs 1.35), so this is more risk for more return, not a better system. Use a limit order: the ETF's first trade of the day is often 1% or more off, and trading at that price would cost about 2.6 points a year.
source: canslim/experiments/cash_fund.py, canslim/cashfund.py
---
**Question.** The main portfolio is only about half invested on average and its cash earns nothing. What if the cash sits in a fund that can be sold any time the market is open?

**Method.** The live portfolio's own code (`cashfund.simulate`), which without the fund equals the backtest simulator exactly. Real NIFTYBEES closes; morning price = previous close moved by the Nifty 50's opening gap. Units bought the previous day can't pay for a stock. Stocks cost 0.3% a trade. Before tax. Chosen after comparing about 15 variations on years already looked at many times, so expect less in real life.

| 2016 to 7 Dec 2026 | Return a year | Sharpe | Worst fall | 2016-22 | 2023-now |
|---|---|---|---|---|---|
| Main rules, cash earns nothing | 23.2% | 1.35 | -24.1% | 19.7% | 29.5% |
| **Cash in NIFTYBEES, 0.1% cost** | **29.3%** | 1.37 | **-38.2%** | 27.2% | 32.7% |
| Cash in NIFTYBEES, 0.3% cost | 27.5% | 1.31 | -40.1% | 25.5% | 30.8% |
| Cash in NIFTYBEES, bought and sold at the day's first trade | 26.7% | 1.27 | -38.5% | 25.9% | 27.9% |
| Nifty 500 (no dividends) | 12.4% | 0.82 | -38.3% | 12.6% | 12.0% |

**Why NIFTYBEES.** Median trading Jul-Sep 2026: about Rs 145 crore a day, against 16 for the next Nifty 50 ETF and 1-3 for the busiest Nifty 500 ETFs.

**Starting in cash.** The same rules already running before 30 Sep 2026 made +15.0% to 18 Dec, against +7.2% for the paper portfolio that started in cash in a correction (Nifty 500 +9.3%, Nifty 50 +13.7%).

**Decision.** The main portfolio is unchanged. This runs beside it as an experiment.
