---
title: Our own stock picks, with the idle cash in gold
date: 2026-12-20
status: Running as a separate paper portfolio
tags: CAN SLIM, gold, idle cash, momentum
takeaway: Main rules unchanged, spare cash in GOLDBEES instead of earning nothing. With the live code 27.4% a year from 2016 to 1 Oct 2026 with the 3-year growth bug fixed (31.6% as it runs now), worst fall -20%, against 23.2% / -21% for momentum + gold and 13.0% / -38% for the Nifty 500 with dividends. It passed every bar written beforehand, but these years have been used for many tests and 2006-2015 cannot be checked, so expect less.
source: canslim/studies/better_system/own_gold.py, own_gold_live.py, canslim/pickgold.py, data/tune/better-system/PLAN8.md
---
**Question.** The user: the momentum picks look bad, our system's picks are much better. Are they, and what if our idle cash sat in gold?

**Whose stocks did better?** The stocks part only, on the same days, average return x 252, 2016 to 1 Oct 2026:

| | ours | 20 momentum stocks | Nifty 500 |
|---|---|---|---|
| rules as they run now | 39.7% | 26.9% | 11.2% |
| growth bug fixed | 30.0% | 28.9% | 10.8% |

With the bug fixed the two are equal (t 0.1). As they run now ours are ahead, but not provably (t 1.6). Since 5 Nov 2026 on paper: ours +6.4%, momentum +8.6%, Nifty 500 +5.9%.

**Why gold helps.** The system has only about half its money in stocks. The other half earned nothing.

| 2016 to 1 Oct 2026, before tax | a year | worst fall |
|---|---|---|
| Our picks, idle cash 0%, bug fixed | 17.1% | -23.9% |
| **Our picks + gold, bug fixed** | **27.4%** | **-20.1%** |
| Our picks + gold, as it runs now | 31.6% | -20.1% |
| Momentum + gold | 23.2% | -21.3% |
| Nifty 500 + dividends | 13.0% | -38.2% |

**Attacks, bug fixed.** Gold at only 8% a year 22.6%; double cost 23.1%; a day late 25.7%; without its 5 best stocks 17.8%; gold traded at the close 27.1%. Behind the Nifty 500 in 24% of one-year and 3% of three-year periods. Harsh tax estimate (all profit short-term, paid every year): 23.3%, momentum + gold on the same basis 19.3%.

**Weak spots.** 2016-26 has been used many times for these rules. 2006-15 has no earnings data, so there is no clean check. Gold is a known winner. 2026 with the bug fixed: +1%.

**Since 30 Sep 2026 (replay):** +0.2%, main portfolio +7.2%, Nifty 500 +9.3%. The gold held in October fell.
