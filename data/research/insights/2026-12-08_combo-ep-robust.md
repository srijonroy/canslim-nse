---
title: Robustness: CAN SLIM + earnings gap-ups under other settings and harsher fills
date: 2026-12-08
status: Robustness check
tags: robustness, earnings gap-up, circuit limits, combined portfolio
takeaway: 2016-22 CAGR across the 7 variants 25.4-29.0% (CAN SLIM alone 19.1%), Sharpe 1.09-1.27 (0.97), worst drop -25.0 to -20.8% (-21.3%). Result fragile: 4 of 7 variants do not beat CAN SLIM alone in both halves (close +10%, volume 2x, volume 4x, buy at the next day's close).
source: canslim/experiments/combo_ep_robust.py, data/tune/combo-ep-robust/results.csv
---
**Question.** Does the CAN SLIM + gap-up result survive nearby thresholds, likely upper-circuit opens and paying the next day's close?

**Method.** (gap-ups yield their
slot to CAN SLIM):
  thresholds   close +5% / +10% (instead of +7%); volume 2x / 4x (instead of 3x)
  fills        skip a gap-up buy when the next day opens at its high after a >= 4.9% gap (likely locked at the upper
               circuit); and buy at the next day's CLOSE instead of the open (paying up)

| period | variant | CAGR % | Sharpe | maxDD % | Sharpe 16-19 | Sharpe 20-22 | invested % | ep trades/yr | ep avg % |
|---|---|---|---|---|---|---|---|---|---|
| 2016-22 | CAN SLIM alone (live) | 19.1 | 0.97 | -21.3 | 0.52 | 1.45 |  |  |  |
| 2016-22 | C1 as tested (close +7%, volume 3x) | 29.0 | 1.27 | -21.3 | 1.08 | 1.49 | 69.0 | 12.0 | 10.8 |
| 2016-22 | close +5% | 28.1 | 1.2 | -24.3 | 0.97 | 1.47 | 72.0 | 15.0 | 8.7 |
| 2016-22 | close +10% | 26.5 | 1.19 | -20.8 | 1.05 | 1.37 | 61.0 | 8.0 | 12.3 |
| 2016-22 | volume 2x | 27.9 | 1.19 | -21.2 | 1.03 | 1.37 | 69.0 | 14.0 | 7.0 |
| 2016-22 | volume 4x | 25.4 | 1.09 | -25.0 | 0.83 | 1.38 | 64.0 | 12.0 | 9.2 |
| 2016-22 | skip likely upper-circuit opens | 29.0 | 1.27 | -21.3 | 1.08 | 1.49 | 69.0 | 12.0 | 10.8 |
| 2016-22 | buy at the next day's close | 28.9 | 1.24 | -21.5 | 1.15 | 1.36 | 70.0 | 13.0 | 10.0 |
| 2023+ | CAN SLIM alone (live) | 30.1 | 1.26 | -15.0 |  |  |  |  |  |
| 2023+ | C1 as tested (close +7%, volume 3x) | 37.3 | 1.39 | -21.6 |  |  | 87.0 | 27.0 | 2.6 |
| 2023+ | close +5% | 41.1 | 1.54 | -18.8 |  |  | 89.0 | 28.0 | 3.4 |
| 2023+ | close +10% | 36.3 | 1.39 | -19.8 |  |  | 80.0 | 21.0 | 2.5 |
| 2023+ | volume 2x | 36.3 | 1.36 | -21.6 |  |  | 87.0 | 27.0 | 2.2 |
| 2023+ | volume 4x | 39.7 | 1.5 | -23.0 |  |  | 87.0 | 27.0 | 3.0 |
| 2023+ | skip likely upper-circuit opens | 37.3 | 1.39 | -21.6 |  |  | 87.0 | 27.0 | 2.6 |
| 2023+ | buy at the next day's close | 36.0 | 1.36 | -24.1 |  |  | 87.0 | 27.0 | 2.5 |

**Decision.** fragile: 4 of 7 variants do not beat CAN SLIM alone in both halves (close +10%, volume 2x, volume 4x, buy at the next day's close)
