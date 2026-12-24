# Better companies than our rules find? "like laurus or wockhardt" (written 2026-12-24, before the results)

Laurus: price rules passed most days since early 2025, kept out by ROE >= 20% (annual figure of March: 16.8%). Wockhardt: loss-making until mid-2025, fails 4 rules.
Known before: dropping the ROE rule 25.4% a year / -38.6 against 35.8 / -27.6; ROE >= 15 37.1 / -24.3; no 3-year rule 34.9 / -21.0; emerging list 21.9 / -39 (all one change at a time, big grid).

**1. All look-alikes, not only the famous ones.** First trading day of each month, 2016 to 2026, bought at the next open, 3 and 6 months, less the average liquid stock. Price rules = trend, within 15% of the year's high, strongest 20%.
  A all our rules | B Laurus type: only ROE fails; B1 ROE on the last four quarters >= 20%, B2 not | C only 3-year growth fails | D Wockhardt type: price rules, but latest quarter's profit growth under 25% and annual ROE under 10% | E price rules, any company.
  Shown: average and middle case, chance of +50% and of -20% in 6 months, 2016-22 and 2023-26.
**2. Where the big winners came from.** Every liquid stock that doubled in the 12 months after each 1 January and 1 July: share that in the first 6 months was on our list, passed the price rules, had a results gap-up.
**3. One rule change, V1:** ROE = profit of the last four known quarters / last known yearly equity (yearly results + 60 days), still >= 20%, instead of last year's profit / equity. First principle: same rule, fresher number. Tested in picks + gap-ups + gold and in our own system on the big grid's simulator.
  Passes if it makes more a year in 2016-22 and in 2023-26 in both systems, worst fall at most 2 points deeper. Then: double costs, without its 5 best stocks, chance (100 runs with as many random extra stocks that pass the price rules). No other version is tried.

## Outcome of 1-3 (2026-12-24)
Extra over the average liquid stock after 6 months: A our list +4.8% (808 cases, t 0.6), **B Laurus type +8.2% (1,874 cases, t 3.8; 16-22 +7.5, 23-26 +8.7)**, C +4.7% (t 2.9), D Wockhardt type +1.8% (643, t -0.2, middle case -5.1%), E price rules +5.1% (t 3.4).
739 of 9,978 stock-starts doubled in 12 months (7.4%): 71% of them passed the price rules in the first 6 months, 9% were on our list. Chance of doubling: 14 to 15% for the list, the price rules and gap-ups alike.
V1 (fresh ROE) fails: picks + gap-ups + gold 35.6 / -34.1 against 35.8 / -27.6, 23-26 39.3 against 45.8; our own system 22.8 / -35.9 against 20.4 / -26.1, 23-26 28.4 against 29.0.

## One follow-up, written before its result: a basket of the Laurus type
Found by looking at the table above, so not a clean test. The ten-stock system picks the highest RS and sells fast; the table held everything for 6 months. So hold it the way the table does:
six parts of the money, one renewed each month; on the first trading day of a month, if the market is in an uptrend, the part is spread equally over all companies of type B that evening (at most a fifth of the part each), bought at the next open, sold 6 months later; money not used is in gold. 0.3% a side on every buy and sale, no stop. No other version is tried.
Same basket with A (our list), D (Wockhardt type) and E (any company passing the price rules) to see what the choice of company adds, and 100 baskets of as many random E companies.
Worth a paper portfolio if B beats E and the Nifty 500 in 2016-22 and in 2023-26, at least 95 of the 100 random baskets, and falls no deeper than the Nifty 500.

## Outcome of the basket (2026-12-24, `studies/grid/laurus_basket.py`): just misses its bar
B 23.7% a year / -27.9 (16-22 21.9, 23-26 26.5), 60% of 1,288 buys at a profit; double costs 22.7; without its 5 best 21.8. E (any company passing the price rules) 22.1 / -31.2 (22.4, 21.3); A our list held this way 20.9 / -37.2; D Wockhardt type 19.1 / -21.6; Nifty 500 12.3 / -38.3.
Fails: not ahead of E in 2016-22, and it beats fewer than 95 of 100 random baskets. So price strength does the work; the earnings rules add little when stocks are simply held 6 months. All of it below picks + gap-ups + gold (35.8). Nothing changed. Delisted companies are missing, which flatters B, D and E.
