---
title: Wider stop: 10-11% instead of 8%
date: 2026-12-08
status: Passed the bar - needs a decision
tags: stop loss, risk, 200-day, VCP, earnings gap-up, CAN SLIM
takeaway: 2016-22 return a year with an 8% / 10% / 11% stop: 200-day pullback, uptrend only 19.2% / 17.7% / 15.6%; VCP breakouts 10.7% / 10.7% / 10.8%; Earnings gap-up 25.0% / 21.7% / 22.8%; CAN SLIM no stop 24.3%, 10% 23.8%, 11% 23.5% (Nifty 500 12.8%). 200-day pullback, uptrend only, 8% stop, 200-day pullback, uptrend only, 10% stop, Earnings gap-up, 8% stop, Earnings gap-up, 10% stop, Earnings gap-up, 11% stop beat Nifty 500 in both halves; a 10-11% stop does not pass the CAN SLIM bar.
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
| 2016-22 | 200-day pullback, uptrend only, 8% stop | 19.2 | 0.76 | -31.7 | 86.0 | 16.0 | 27.0 | 90.9 | -10.0 | 69.0 | 0.58 | 14.4 | 0.95 | 25.7 |  | True |
| 2016-22 | 200-day pullback, uptrend only, 10% stop | 17.7 | 0.68 | -25.6 | 88.0 | 13.0 | 32.0 | 86.0 | -12.1 | 59.0 | 0.36 | 10.9 | 1.0 | 27.1 |  | True |
| 2016-22 | 200-day pullback, uptrend only, 11% stop | 15.6 | 0.55 | -31.8 | 89.0 | 14.0 | 32.0 | 81.3 | -12.9 | 59.0 | 0.29 | 10.1 | 0.81 | 23.1 |  | False |
| 2016-22 | VCP breakouts, 8% stop | 10.7 | 0.3 | -24.0 | 88.0 | 11.0 | 39.0 | 42.0 | -9.8 | 52.0 | 0.13 | 7.7 | 0.46 | 14.3 |  | False |
| 2016-22 | VCP breakouts, 10% stop | 10.7 | 0.3 | -25.1 | 88.0 | 10.0 | 42.0 | 44.6 | -11.1 | 43.0 | 0.15 | 8.0 | 0.46 | 14.3 |  | False |
| 2016-22 | VCP breakouts, 11% stop | 10.8 | 0.31 | -24.4 | 89.0 | 9.0 | 43.0 | 46.1 | -11.4 | 41.0 | 0.14 | 7.9 | 0.48 | 14.6 |  | False |
| 2016-22 | Earnings gap-up, 8% stop | 25.0 | 1.02 | -26.0 | 76.0 | 13.0 | 39.0 | 83.6 | -9.6 | 50.0 | 0.46 | 13.0 | 1.64 | 42.7 |  | True |
| 2016-22 | Earnings gap-up, 10% stop | 21.7 | 0.84 | -28.4 | 78.0 | 11.0 | 39.0 | 85.8 | -10.4 | 45.0 | 0.41 | 12.4 | 1.3 | 34.9 |  | True |
| 2016-22 | Earnings gap-up, 11% stop | 22.8 | 0.91 | -31.2 | 81.0 | 10.0 | 46.0 | 82.2 | -11.0 | 40.0 | 0.37 | 11.8 | 1.53 | 38.9 |  | True |
| 2016-22 | CAN SLIM live (no stop) | 24.3 | 1.21 | -23.3 | 48.0 | 44.0 | 38.0 | 23.9 | -6.4 | 0.0 | 0.67 | 14.8 | 1.83 | 37.8 | -0.02 | False |
| 2016-22 | CAN SLIM, 10% stop | 23.8 | 1.2 | -21.9 | 47.0 | 44.0 | 38.0 | 24.1 | -6.5 | 14.0 | 0.68 | 14.7 | 1.78 | 36.8 | -0.05 | False |
| 2016-22 | CAN SLIM, 11% stop | 23.5 | 1.17 | -22.2 | 47.0 | 45.0 | 38.0 | 23.8 | -6.6 | 12.0 | 0.64 | 14.2 | 1.78 | 36.9 | -0.04 | False |
| 2023+ | Nifty 500 (index) | 9.8 | 0.26 | -18.8 |  |  |  |  |  |  |  |  |  |  |  | False |
| 2023+ | 200-day pullback, uptrend only, 8% stop | -2.1 | -0.4 | -46.7 | 74.0 | 27.0 | 23.0 | 33.5 | -10.2 | 69.0 |  |  |  |  |  | False |
| 2023+ | 200-day pullback, uptrend only, 10% stop | 0.0 | -0.28 | -45.4 | 76.0 | 22.0 | 29.0 | 27.5 | -11.6 | 59.0 |  |  |  |  |  | False |
| 2023+ | 200-day pullback, uptrend only, 11% stop | 0.9 | -0.25 | -43.7 | 76.0 | 21.0 | 32.0 | 29.7 | -12.8 | 54.0 |  |  |  |  |  | False |
| 2023+ | VCP breakouts, 8% stop | 9.7 | 0.26 | -21.0 | 95.0 | 12.0 | 40.0 | 38.5 | -9.1 | 55.0 |  |  |  |  |  | False |
| 2023+ | VCP breakouts, 10% stop | 14.8 | 0.58 | -21.2 | 95.0 | 11.0 | 44.0 | 59.3 | -11.6 | 54.0 |  |  |  |  |  | False |
| 2023+ | VCP breakouts, 11% stop | 17.9 | 0.83 | -18.4 | 97.0 | 9.0 | 50.0 | 66.7 | -12.4 | 50.0 |  |  |  |  |  | False |
| 2023+ | Earnings gap-up, 8% stop | 27.1 | 1.17 | -27.9 | 92.0 | 16.0 | 43.0 | 59.9 | -9.0 | 54.0 |  |  |  |  |  | False |
| 2023+ | Earnings gap-up, 10% stop | 26.9 | 1.15 | -30.2 | 92.0 | 14.0 | 44.0 | 65.1 | -10.8 | 46.0 |  |  |  |  |  | False |
| 2023+ | Earnings gap-up, 11% stop | 26.7 | 1.12 | -30.3 | 92.0 | 13.0 | 46.0 | 63.2 | -11.1 | 44.0 |  |  |  |  |  | False |
| 2023+ | CAN SLIM live (no stop) | 34.3 | 1.42 | -15.0 | 66.0 | 59.0 | 43.0 | 19.5 | -7.6 | 0.0 |  |  |  |  | 1.46 | False |
| 2023+ | CAN SLIM, 10% stop | 35.0 | 1.47 | -15.2 | 65.0 | 61.0 | 43.0 | 19.9 | -7.7 | 18.0 |  |  |  |  | 1.36 | False |
| 2023+ | CAN SLIM, 11% stop | 34.4 | 1.44 | -15.2 | 65.0 | 61.0 | 42.0 | 19.8 | -7.6 | 15.0 |  |  |  |  | 1.35 | False |

**Decision.** 200-day pullback, uptrend only, 8% stop, 200-day pullback, uptrend only, 10% stop, Earnings gap-up, 8% stop, Earnings gap-up, 10% stop, Earnings gap-up, 11% stop beat Nifty 500 in both halves; a 10-11% stop does not pass the CAN SLIM bar
