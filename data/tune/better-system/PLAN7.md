# Stack returns that do not fall together (written 2026-12-20, before any of these mixes was run)

PLAN6 (hidden upgrades) FAILED: 14 of 100. Four event signals in a row (bulk deals, buybacks, upgrades, jumps) are luck or worse. No more stock tips.

**Why this could work.** No forecast is needed. Momentum stocks, gold and US technology earn money for different reasons and rarely fall together; a mix
set back to its weights every month falls less than its parts. Gold through futures needs little cash, so the same rupee can also hold stocks. The price of that is
the futures premium, about 7% a year, which is charged here.

**Parts.** Momentum = M1, unchanged. Gold = GOLDBEES. US = Nasdaq-100 in rupees, one day late (the US closes after India), no dividend credited (it roughly pays the fund fee).
Gold futures = gold's return less 7.3% a year. Back to weights on the first day of a month, 0.4% on what is moved. Idle cash 0%.

| | momentum | Nasdaq-100 | gold fund | gold futures | total |
|---|---|---|---|---|---|
| M4 (today's best) | 50 | - | 50 | - | 100 |
| C1 thirds | 33 | 33 | 33 | - | 100 |
| C2 | 50 | 50 | - | 50 | 150 |
| C3 | 100 | - | - | 50 | 150 |
| C4 | 75 | - | - | 75 | 150, 25 cash as margin |

**Choose on 2016 to 1 Oct 2026:** the highest return above M4's with a worst fall no deeper than -28%. One winner.
**Check it on 2006-2015:** return above M4's and the Nifty 500's, worst fall no deeper than M4's -47.3%.
**Then try to break it:** double cost, a day late, futures premium 10%, S&P 500 instead of the Nasdaq, without the 5 best stocks, gold and Nasdaq each cut to 8% a year.
**Known weakness, stated first:** gold and the Nasdaq are known winners of these 20 years, and all parts have been seen in both periods. The 8% attack is there for that reason.
It is no new stock-picking skill. If it passes it runs as its own paper portfolio; the main one is not touched.

**RESULT.** C1 chosen (23.8 / -21.8) and passed the check (15.8 / -40.2 against M4 15.2 / -47.3, Nifty 500 12.0 / -63.8). Live code 22.5 and 15.3. Runs as `canslim/threeway.py`, with QQQ instead of MON100.
