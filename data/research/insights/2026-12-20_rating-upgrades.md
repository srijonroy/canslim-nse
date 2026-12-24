---
title: Rating upgrades and insider buying looked better than chance
date: 2026-12-20
status: Edge refuted the same day by a bigger test (see hidden-upgrades)
tags: credit rating, insider buying, gold, momentum, out of sample, delisted stocks
takeaway: Stocks bought after a credit-rating upgrade and held a year beat random similar-sized stocks in 97 of 100 runs in 2016-2026 and 99 of 100 in 2012-2015, years never used for it. Half upgrades (idle money in gold), half momentum + gold made 21.7% and 21.0% a year with the live code (Nifty 500 13.0% and 18.4%). It missed its written pass mark: the worst fall in 2012-2015 was deeper than the index's (-21% against -16%). The replay since 30 Sep 2026 is -2.2% against +9.3%.
source: canslim/studies/better_system/ (ratings.py, insiders.py, informed.py, thirds.py, live_code.py), canslim/upgrades.py, data/tune/better-system/PLAN2.md and PLAN3.md
---
**Later the same day:** 964 upgrades hidden in PDFs, never tested before, made 10.0% a year and beat only 14 of 100 random runs. The upgrade result below was most likely luck. See 2026-12-20_hidden-upgrades.

**Why it could work.** Rating agencies see a company's books, insiders know their business, and the market reacts slowly to both.

| A year / worst fall, 0.3% a side, before tax | 2016 to 1 Oct 2026 | 2012-2015 |
|---|---|---|
| Nifty 500 + dividends | 13.0 / -38 | 18.4 / -16 |
| Momentum + gold | 23.2 / -21 | 12.6 / -19 |
| R1 upgrades alone, idle cash 0% | 13.3 / -44 | 27.8 |
| R3 upgrades, idle money in gold | 21.3 / -39 | 29.1 / -22 |
| **R4 half R3, half momentum + gold** | 22.5 / -23 | **20.8 / -21** |
| R4 with the live code | 21.7 / -24 | 21.0 / -21 |
| I1 insider buys alone | 19.1 / -59 | no data |
| Thirds: upgrades + insiders, momentum, gold | 22.5 / -28 | 14.6 / -15 (upgrades only) |

**Is it skill?** Against 100 runs of random stocks of similar traded value on the same days: upgrades 13.3 vs a median of 7.4 (97 of 100), in 2012-2015 27.8 vs 17.4 (99 of 100); insider buys 19.1 vs 14.9 (99 of 100). Jumps after results managed 24 of 30.

**Weak spots.**
- FAILED its bar on the worst fall in 2012-2015. Only the upgrade rule was unseen there; momentum + gold had been tested on those years.
- Upgrades alone lean on big winners: without the best 5, 8.2% a year since 2016; without the best 10, 4.8%.
- Upgrades alone made 8.2% a year from 2023, behind the Nifty 500 (11.0%). The mix made 22.5% there because of gold and momentum.
- Few and uneven signals: 12 to 76 a year, 213 in 2022, because NSE filings changed their wording. Many upgrades are never worded as such.
- In 2016-2026 the mix is no better than momentum + gold alone. Its advantage is 2012-2015.
- After tax (estimate, a little too good because idle gold is taxed once at the end): the mix 20.9%, momentum + gold 21.3%. Thirds after tax: 20.7%, midcap momentum fund 18.2%, Nifty 500 fund 11.8% (estimates).
- Candidates tried in this search on 2016-2026: 12, plus stress tests.

**Do not tune it.** Both periods are now spent. Only the live record from 2026-12-21 counts.
