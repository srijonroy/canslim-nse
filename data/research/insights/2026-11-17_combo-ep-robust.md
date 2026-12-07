---
title: Robustness: CAN SLIM + earnings gap-ups under other settings and harsher fills
date: 2026-11-17
status: Robustness check
tags: robustness, earnings gap-up, circuit limits, combined portfolio
takeaway: 2016-22 CAGR across the 7 variants 32.2-36.1% (CAN SLIM alone 25.6%), Sharpe 1.41-1.61 (1.34), worst drop -25.5 to -20.9% (-21.1%). Result fragile: 3 of 7 variants do not beat CAN SLIM alone in both halves (volume 2x, volume 4x, buy at the next day's close).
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
| 2016-22 | CAN SLIM alone (live) | 25.6 | 1.34 | -21.1 | 1.01 | 1.72 |  |  |  |
| 2016-22 | C1 as tested (close +7%, volume 3x) | 36.1 | 1.61 | -22.6 | 1.42 | 1.84 | 70.0 | 12.0 | 11.4 |
| 2016-22 | close +5% | 33.8 | 1.46 | -25.3 | 1.21 | 1.75 | 73.0 | 14.0 | 8.8 |
| 2016-22 | close +10% | 34.1 | 1.55 | -22.8 | 1.38 | 1.78 | 63.0 | 8.0 | 14.1 |
| 2016-22 | volume 2x | 32.9 | 1.41 | -22.6 | 1.38 | 1.49 | 70.0 | 13.0 | 7.2 |
| 2016-22 | volume 4x | 32.2 | 1.43 | -20.9 | 1.21 | 1.69 | 64.0 | 11.0 | 9.4 |
| 2016-22 | skip likely upper-circuit opens | 36.1 | 1.61 | -22.6 | 1.42 | 1.84 | 70.0 | 12.0 | 11.4 |
| 2016-22 | buy at the next day's close | 34.6 | 1.51 | -25.5 | 1.41 | 1.65 | 70.0 | 11.0 | 8.6 |
| 2023+ | CAN SLIM alone (live) | 34.4 | 1.41 | -14.2 |  |  |  |  |  |
| 2023+ | C1 as tested (close +7%, volume 3x) | 41.7 | 1.55 | -25.5 |  |  | 87.0 | 22.0 | 2.6 |
| 2023+ | close +5% | 45.3 | 1.7 | -18.1 |  |  | 89.0 | 22.0 | 3.6 |
| 2023+ | close +10% | 40.0 | 1.51 | -23.0 |  |  | 80.0 | 18.0 | 2.2 |
| 2023+ | volume 2x | 40.0 | 1.48 | -25.5 |  |  | 87.0 | 22.0 | 1.8 |
| 2023+ | volume 4x | 40.8 | 1.51 | -27.2 |  |  | 87.0 | 22.0 | 2.5 |
| 2023+ | skip likely upper-circuit opens | 41.7 | 1.55 | -25.5 |  |  | 87.0 | 22.0 | 2.6 |
| 2023+ | buy at the next day's close | 39.3 | 1.47 | -26.7 |  |  | 87.0 | 22.0 | 2.2 |

**Decision.** fragile: 3 of 7 variants do not beat CAN SLIM alone in both halves (volume 2x, volume 4x, buy at the next day's close)
