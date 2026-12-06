---
title: When Nifty falls, what goes up? Gold, US stocks and simple mixes since 2006
date: 2026-12-05
status: Research only
tags: diversification, gold, US stocks, asset allocation
takeaway: Gold was up or flat in all 12 Nifty falls of 10%+ since 2008. A yearly-rebalanced 1/3 Nifty / gold / S&P 500 mix made 14.0% a year since 2006 with a -20% worst fall, vs 12.3% and -55% for Nifty alone. For CAN SLIM, 30% in gold cost about 2.5 points a year (27.9% -> 25.4%) and cut the worst fall from -14% to -9%.
source: canslim/studies/assets_yahoo.py, assets_load.py, assets_analyse.py, diversify.py, canslim_blend.py; data/tune/diversify/
---
**Question.** When Nifty is not making money, does gold or another asset? And is there a simple mix that does better across all years?

**Method.** NSE ETFs from the bhavcopies (GOLDBEES, SILVERBEES, Nasdaq-100, Hang Seng; split-proof PREVCLOSE returns, 2007-2026), plus Yahoo S&P 500, Nasdaq-100 and world gold converted to rupees. Monthly, Jan 2006 - Nov 2026. Rules fixed in advance (no tuning): fixed mixes rebalanced each January, equal risk, 10-month trend filter, dual momentum. GOLDBEES used wherever it exists (world gold in rupees overstates Indian gold because of import-duty changes). Dividends and fund fees added, 0.25% cost per rupee traded, cash 6%.

**When Nifty fell 10%+:** gold was up or flat every time since 2008 (2008 -60% -> gold +6%; 2011 -28% -> +37%; 2020 -38% -> 0%). In months Nifty fell more than 5%, gold averaged +2.4%. Nasdaq-100 in rupees helped sometimes but fell in 2020 (-18%) and 2021-22 (-12%).

| Strategy, 2006-2026 | % a year | worst fall | worst year |
|---|---|---|---|
| 100% Nifty 50 | 12.3 | -54.6 | -51 |
| 1/3 Nifty / gold / S&P 500 (yearly) | 14.0 | -20.1 | -17 |
| 1/3 with Nasdaq-100 instead | 15.6 | -21.1 | -19 |
| Trend filter, equal risk | 12.1 | -8.6 | -4 |
| Dual momentum, best 1 | 10.7 | -35.3 | -26 |

| With CAN SLIM, 2016 - Oct 2026 | % a year | worst fall | worst year |
|---|---|---|---|
| 100% CAN SLIM (backtest) | 27.9 | -14.2 | -9.1 |
| 70 CAN SLIM / 30 gold | 25.4 | -9.4 | -4.5 |
| 60 CAN SLIM / 20 gold / 20 S&P | 24.6 | -8.5 | -3.5 |

Monthly correlation with CAN SLIM: gold -0.13, S&P 500 +0.14, Nifty +0.31.

**Decision.** Nothing changed. For someone holding only Nifty, adding gold (and some US stocks) is the clearest improvement. For CAN SLIM a gold sleeve only trades return for a smaller fall; not adopted.
