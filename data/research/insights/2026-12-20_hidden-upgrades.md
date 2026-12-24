---
title: The rating upgrades hidden in PDFs show the edge was luck
date: 2026-12-20
status: Rejected
tags: credit rating, out of sample, PDF reading, text recognition
takeaway: About 95% of rating notices since 2019 hide the direction in the attached PDF. Reading 9,454 of them gave 964 upgrades never tested before. Bought and held a year they made 10.0% a year against 13.5% for the Nifty 500 with dividends, worst fall -71%, and beat only 14 of 100 random portfolios. The earlier result (97 and 99 of 100) does not hold up.
source: canslim/studies/better_system/rating_links.py, rating_pdfs.py, ocr.ps1, missed.py, data/tune/better-system/PLAN6.md
---
**Method.** Every NSE rating notice from 2016 to 1 Oct 2026 for the 750 most traded stocks whose one-line text does not say "upgrade". PDFs and ZIPs read by fixed rules, 985 scans by Windows' text recognition. Hand checks without prices: a first 60 had about 10 wrong, the rules were fixed, a fresh 60 had 59 right. Rules frozen, then one test.

| From 11 Jan 2016 | a year | worst fall |
|---|---|---|
| Nifty 500 + dividends | 13.5% | -38% |
| **New upgrades, same rules as before** | **10.0%** | **-71%** |
| Random similar-sized stocks, same days (100 runs) | median 13.0%, 95th 17.7% | |
| Without the 5 best stocks | 7.9% | -71% |

**What it means.** The "Rating upgrades mix" paper portfolio rests on an edge that is probably not there. Its backtest was carried by momentum and gold. The second test (all upgrades in the mix) was not run because the first failed.
