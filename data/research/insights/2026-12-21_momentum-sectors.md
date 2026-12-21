---
title: Momentum inside strong sectors - better on 2016-2026, worse on 2006-2015
date: 2026-12-21
status: Failed; nothing adopted
tags: momentum, sectors, industry momentum, out of sample
takeaway: Buying the strongest stocks only in the top third of sectors made 32.6% a year on 2016-2026 against 29.2% for plain momentum on the same stocks, but on 2006-2015 it made 17.5% against 22.9% and was worse in every sub-period. Three rounds, nine ideas: every improvement found on 2016-2026 vanished on the unseen years. Plain momentum is the edge; gold beside it is the crash fix.
source: data/tune/giant/PLAN3.md (written first), canslim/studies/giant/test3.py, data/tune/giant/result3.txt
---
Pool: stocks with a Screener industry label only (about 65% of the most traded stocks in 2006-12, 80-94% later; the missing ones are mostly dead companies, so absolute 2006-2015 figures are flattered). Judged only against plain momentum on the same pool (G0L). Sector = broader Screener industry, about 30 with 3+ members per month.

| a year / worst fall | 2016 to 1 Oct 2026 | 2006-2015 |
|---|---|---|
| Nifty 500 + dividends | 13.0 / -38 | 12.0 / -64 |
| G0L plain momentum, labelled stocks | 29.2 / -44 | 22.9 / -75 |
| **S1 only stocks in the top third of sectors** | **32.6 / -44** | **17.5 / -75** |
| S2 momentum + sector strength tilt | 26.8 / -48 | not run |

S1 lost to G0L on 2006-2015 in every sub-period (2006-07 82 vs 93, 2008-09 -30 vs -26, 2010-12 11 vs 17, 2013-15 30 vs 33), also at double cost and a day late.

2006-2015 has now been used for momentum three times (momentum + gold, residual momentum, sectors), so it is weakening as a check.
