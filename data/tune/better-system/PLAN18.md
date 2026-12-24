# If the rules had been fixed on 31 December 2025 (written 2026-12-24, before the result)

User: "if the system was built on prev year we would have made profits or not".
The 40,000 rule sets of the big grid (daily values saved on 23 Dec). Choosing uses 2016 to 31 Dec 2025 only, by the grid's own rule P1: ahead of the live rules in both halves of the past, worst fall at most 3 points deeper, then the highest return a year. Then 2026 (to 18 Dec, where the grid ends) is run once, started in cash on 1 January.
Two families: picks + gap-ups + gold (all rule sets), and our own system (rule sets without gap-ups and with idle cash). Shown for each: the best one and the 20 best, whether they bought CUPID and when, and 2026 without CUPID.
Also: how many of all 40,000 made money in 2026, and what share of a fixed random sample of 400 bought CUPID.
Known before this: walk_forward.csv says +19.5% for the best and +14.9% for the 20 best in the first family, held over from 2025. Nothing is chosen for live use from this.

## Outcome (2026-12-24, `studies/grid/built2025.py`)
Of 40,000 rule sets 88% made money in 2026, middle +24.3%. Random 400 from cash: 85% bought CUPID; without CUPID the middle is +15.4% and 82% made money.
Picks + gap-ups + gold: 119 sets qualify on 2016-25; the best made +18.3% in 2026 (without CUPID +7.9%), the 20 best +13.8% on average, only 10 of 20 made money. Live rules +36.4%, but those were settled with 2026 in view.
Our own system: 700 sets, only 2 beat the live rules on 2016-25; they made +36.5% and +57.7%; one never bought CUPID. Live rules +32.8% (old money rule). 85% of the 700 made money, middle +15.2%.
Choosing anew every 1 January 2019-2026 (walk_forward.csv): about 33.6% a year, 6 of 8 years up. Limits: the list of knobs was drawn up in 2026, delisted stocks are missing from the grid data.
