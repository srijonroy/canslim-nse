---
title: Wider stop: 10-11% instead of 8%
date: 2026-11-17
status: Passed the bar - needs a decision
tags: stop loss, risk, 200-day, VCP, earnings gap-up, CAN SLIM
takeaway: 2016-22 return a year with an 8% / 10% / 11% stop: 200-day pullback, uptrend only 17.3% / 15.0% / 20.5%; VCP breakouts 9.4% / 8.4% / 8.8%; Earnings gap-up 24.6% / 21.1% / 22.9%; CAN SLIM no stop 25.6%, 10% 25.3%, 11% 25.4% (Nifty 500 12.8%). 200-day pullback, uptrend only, 10% stop, 200-day pullback, uptrend only, 11% stop, Earnings gap-up, 8% stop, Earnings gap-up, 10% stop beat Nifty 500 in both halves; a 10-11% stop does not pass the CAN SLIM bar.
source: canslim/experiments/wider_stop.py, data/tune/wider-stop/results.csv
---
**Question.** Most trades in the standalone strategies ended at the 8% stop. Does a 10-11% stop let more of them work, and does it help CAN SLIM?

**Method.** ,
same simulator (experiments/ma200_touch.simulate: 10 slots, next open, 0.3% per side, stop on closes, 25% trail from
the peak once in profit), stop 8% vs 10% vs 11%:
  200-day pullback, market uptrend only   (best version of experiments/ma200_touch.py)
  VCP breakouts                           (experiments/vcp.py)
  Earnings gap-up                         (experiments/early_signals.py, stocks not yet on the CAN SLIM list)
And the live CAN SLIM system (no stop today) with a 10% / 11% stop.

| period | variant | CAGR % | Sharpe | maxDD % | invested % | trades/yr | win % | avg win % | avg loss % | stopped % | Sharpe 16-19 | CAGR 16-19 | Sharpe 20-22 | CAGR 20-22 | big Sharpe | passes bar |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2016-22 | Nifty 500 (index) | 12.8 | 0.39 | -38.3 |  |  |  |  |  |  | 0.32 | 10.2 | 0.48 | 16.3 |  | False |
| 2016-22 | 200-day pullback, uptrend only, 8% stop | 17.3 | 0.65 | -34.4 | 87.0 | 15.0 | 27.0 | 85.1 | -10.3 | 70.0 | 0.24 | 9.3 | 1.06 | 28.6 |  | False |
| 2016-22 | 200-day pullback, uptrend only, 10% stop | 15.0 | 0.52 | -33.2 | 88.0 | 12.0 | 27.0 | 94.1 | -11.8 | 64.0 | 0.41 | 11.9 | 0.64 | 19.2 |  | True |
| 2016-22 | 200-day pullback, uptrend only, 11% stop | 20.5 | 0.82 | -26.2 | 90.0 | 11.0 | 33.0 | 94.6 | -11.7 | 51.0 | 0.58 | 14.4 | 1.07 | 28.8 |  | True |
| 2016-22 | VCP breakouts, 8% stop | 9.4 | 0.22 | -24.1 | 87.0 | 12.0 | 43.0 | 34.7 | -9.7 | 51.0 | 0.18 | 8.5 | 0.25 | 10.2 |  | False |
| 2016-22 | VCP breakouts, 10% stop | 8.4 | 0.15 | -26.1 | 87.0 | 11.0 | 38.0 | 40.4 | -11.0 | 46.0 | 0.16 | 8.2 | 0.15 | 8.6 |  | False |
| 2016-22 | VCP breakouts, 11% stop | 8.8 | 0.18 | -24.6 | 88.0 | 10.0 | 41.0 | 39.0 | -11.5 | 41.0 | 0.16 | 8.2 | 0.21 | 9.6 |  | False |
| 2016-22 | Earnings gap-up, 8% stop | 24.6 | 1.01 | -25.5 | 75.0 | 13.0 | 39.0 | 82.9 | -9.5 | 50.0 | 0.41 | 12.2 | 1.66 | 43.0 |  | True |
| 2016-22 | Earnings gap-up, 10% stop | 21.1 | 0.81 | -29.8 | 78.0 | 11.0 | 39.0 | 84.7 | -10.4 | 45.0 | 0.38 | 11.9 | 1.28 | 34.3 |  | True |
| 2016-22 | Earnings gap-up, 11% stop | 22.9 | 0.92 | -28.6 | 82.0 | 10.0 | 47.0 | 81.5 | -11.0 | 37.0 | 0.31 | 10.8 | 1.61 | 40.9 |  | False |
| 2016-22 | CAN SLIM live (no stop) | 25.6 | 1.34 | -21.1 | 44.0 | 39.0 | 42.0 | 23.1 | -6.2 | 0.0 | 1.01 | 18.4 | 1.72 | 35.7 | 0.03 | False |
| 2016-22 | CAN SLIM, 10% stop | 25.3 | 1.34 | -19.0 | 43.0 | 39.0 | 42.0 | 22.9 | -6.1 | 12.0 | 0.98 | 17.7 | 1.75 | 35.8 | 0.05 | False |
| 2016-22 | CAN SLIM, 11% stop | 25.4 | 1.35 | -19.0 | 43.0 | 39.0 | 42.0 | 22.9 | -6.1 | 9.0 | 0.99 | 17.9 | 1.76 | 35.8 | 0.04 | False |
| 2023+ | Nifty 500 (index) | 9.8 | 0.26 | -18.8 |  |  |  |  |  |  |  |  |  |  |  | False |
| 2023+ | 200-day pullback, uptrend only, 8% stop | 23.7 | 0.66 | -19.9 | 79.0 | 18.0 | 37.0 | 58.2 | -9.4 | 53.0 |  |  |  |  |  | False |
| 2023+ | 200-day pullback, uptrend only, 10% stop | 20.9 | 0.73 | -16.6 | 78.0 | 16.0 | 39.0 | 54.9 | -10.8 | 47.0 |  |  |  |  |  | False |
| 2023+ | 200-day pullback, uptrend only, 11% stop | 8.6 | 0.1 | -29.1 | 76.0 | 17.0 | 35.0 | 35.2 | -11.7 | 45.0 |  |  |  |  |  | False |
| 2023+ | VCP breakouts, 8% stop | 11.6 | 0.4 | -22.0 | 94.0 | 12.0 | 41.0 | 41.1 | -9.5 | 57.0 |  |  |  |  |  | False |
| 2023+ | VCP breakouts, 10% stop | 18.9 | 0.84 | -22.9 | 94.0 | 11.0 | 48.0 | 65.4 | -11.8 | 52.0 |  |  |  |  |  | False |
| 2023+ | VCP breakouts, 11% stop | 17.3 | 0.8 | -18.4 | 97.0 | 9.0 | 47.0 | 69.0 | -12.4 | 53.0 |  |  |  |  |  | False |
| 2023+ | Earnings gap-up, 8% stop | 28.5 | 1.2 | -29.1 | 92.0 | 16.0 | 44.0 | 58.8 | -9.1 | 49.0 |  |  |  |  |  | False |
| 2023+ | Earnings gap-up, 10% stop | 27.0 | 1.15 | -29.8 | 92.0 | 14.0 | 48.0 | 60.4 | -10.9 | 42.0 |  |  |  |  |  | False |
| 2023+ | Earnings gap-up, 11% stop | 26.2 | 1.09 | -30.0 | 92.0 | 13.0 | 48.0 | 60.9 | -11.3 | 40.0 |  |  |  |  |  | False |
| 2023+ | CAN SLIM live (no stop) | 34.4 | 1.41 | -14.2 | 63.0 | 56.0 | 40.0 | 23.8 | -7.1 | 0.0 |  |  |  |  | 1.63 | False |
| 2023+ | CAN SLIM, 10% stop | 29.5 | 1.2 | -18.6 | 62.0 | 59.0 | 39.0 | 23.4 | -7.7 | 21.0 |  |  |  |  | 1.62 | False |
| 2023+ | CAN SLIM, 11% stop | 31.1 | 1.26 | -16.3 | 62.0 | 58.0 | 39.0 | 23.9 | -7.5 | 16.0 |  |  |  |  | 1.61 | False |

**Decision.** 200-day pullback, uptrend only, 10% stop, 200-day pullback, uptrend only, 11% stop, Earnings gap-up, 8% stop, Earnings gap-up, 10% stop beat Nifty 500 in both halves; a 10-11% stop does not pass the CAN SLIM bar
