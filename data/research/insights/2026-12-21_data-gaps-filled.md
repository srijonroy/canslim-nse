---
title: Data gaps filled - CUPID back on real figures, BSE-only companies added
date: 2026-12-21
status: Live (scans since 30 Sep recomputed; backtest matches paper on all 55 scans)
tags: data, fundamentals, CUPID, NSE Ltd, BSE, half-yearly
takeaway: Filling missing quarters (Screener standalone, NSE filings, year totals) instead of failing them puts the live rules at 23.7% a year since 2016 (20.6% with gaps failing), 32.4% since 2023 and +34.7% in 2026. CUPID passes on real figures (3-year growth 88% a year). NSE Ltd is now seen but fails on its own numbers.
source: canslim/fillgaps.py, canslim/data.py (_fill_gaps, _spans), canslim/factors.py (STICKY, yearly estimate), canslim/prices.py (bse_only)
---
**Why.** The growth-rule fix (unknown 3-year growth = fail) dropped CUPID, whose real growth is far above 15%: our data had no results for it from Mar 2022 to Sep 2023. The user also asked why NSE Ltd, listed only on BSE since 24 Sep 2026 and up about 40%, was never seen.

**What was filled.** Blank quarters only, in this order: Screener's standalone history (558 consolidated companies with holes), NSE's own result filings (374 quarters; no machine-readable files before 2018), and the year's total minus the other three quarters (101). Half-yearly reporters are recognised (130 companies) and their two halves add up to the 12-month profit. When no quarters exist 3 years back, the yearly results around that date are used. Quarters worked out from a year total count as known only when that year's results were out.

**Still blank** among stocks ever above Rs 3 Cr a day: about 400-500 quarters a year in 2012-17, 85-163 a year in 2018-22, 8 in 2026. The 2016-18 backtest years still have more holes than later years.

**Companies listed only on BSE** (70 now, list checked weekly): prices from Fyers BSE, fundamentals from Screener by BSE code. NSE Ltd fails anyway: 3-year profit growth 11.7% a year (FY26 Rs 10,302 Cr after Rs 12,188 Cr in FY25) and under 200 days of prices for the trend rule.

**Backtest, live rules, idle cash at 6%, same code before and after:**

| | gaps fail | gaps filled |
|---|---|---|
| 2016-22 | 20.8% a year, worst fall -20.6% | 19.3%, -20.4% |
| 2023 on | 20.6%, -13.3% | 32.4%, -12.8% |
| 2016 on | 20.6% | 23.7% |
| 2026 | +6.7% | +34.7% |

2016-22 does not improve (the old holes are still there); the gain is in recent years, where the data is now nearly complete. The 2026 figure leans on CUPID.

**Paper portfolio** (30 Sep to 18 Dec): Rs 10,62,489 (+6.2%), against Rs 10,71,711 with the old carried-over figures and Rs 10,59,570 with gaps failing.
