---
title: Something better than everything: jumps after results, with idle money in gold
date: 2026-12-20
status: Passed its written bar, but the edge is not proven - needs a decision
tags: earnings gap-up, momentum, gold, out of sample, delisted stocks, tax
takeaway: Buying jumps after results with idle money in gold made 22.2% a year in 2016-2026 and 20.0% in 2006-2015, years never used for jumps. But random stocks bought on the same days with the same sell rules made 19.0% and 14.6%, and without its 5 best stocks it made 11.2% in 2006-2015, less than the Nifty 500. Half of it plus half momentum + gold made 22.9% and 18.0%. No system was best in both periods on return and worst fall.
source: canslim/studies/better_system/, data/tune/better-system/ (PLAN.md was written before the first result)
---
| A year / worst fall, 0.3% a side, before tax | 2016 to 1 Oct 2026 | 2006-2015 |
|---|---|---|
| Nifty 500 + dividends | 13.0 / -38 | 12.0 / -64 |
| Nifty500 Momentum 50 + dividends | 17.6 / -38 | 12.0 / -70 |
| Midcap150 Momentum 50 + dividends | 19.9 / -39 | 10.9 / -73 |
| Momentum, 20 stocks | 26.9 / -37 | 17.4 / -78 |
| Momentum + gold | 23.2 / -21 | 15.2 / -47 |
| **B3: jumps, idle money in gold** | 22.2 / -27 | 20.0 / -50 |
| **Half B3, half momentum + gold** (afterthought) | 22.9 / -23 | 18.0 / -45 |

The momentum indices have a data gap in 2013-2015, so their 2006-2015 worst fall could be understated.

**Attacks on B3 (2016-26 / 2006-15, a year).** Without its 5 best stocks 16.8 / 11.2; a day late 21.9 / 15.1; double cost 21.1 / 18.7; 10 slots 26.7 / 15.6; 12% stop 22.7 / 15.7; any jump, not only after results 14.8 / 9.2. Random stocks on the same days: median 19.0 (16.0-23.7) / 14.6 (7.0-23.8); B3 beat 24 of 30 in each period, so luck is not ruled out. EVEREADY (+999%, 2013-15) is a large part of 2006-2015. It was behind momentum + gold in 65% of one-year periods since 2016.

**Correction to the earlier gap-up result.** On data with dead stocks, jumps alone with idle cash at 0% made 16.0% (20 slots) to 20.9% (10 slots) since 2016, 12-13% since 2023. Weaker than the 2026-12-19 study suggested.

**After tax, 2016-2026 (estimate).** Momentum + gold 21.3%, momentum stocks 24.4%, Midcap150 Momentum 50 fund 18.2%, Nifty500 Momentum 50 fund 16.0%, Nifty 500 fund 11.8%.

**Data fix.** Some old NSE files print an opening price of 0 (2,670 cells). The first 2006-2015 run crashed on one; they now count as no trade. B3's and momentum + gold's figures did not change.

**Do not tune this.** A 20% trail looks better in both periods, but both have now been seen. No unseen NSE years are left for jumps, momentum or gold; only the live record can add evidence.
