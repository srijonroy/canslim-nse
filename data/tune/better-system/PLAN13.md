# More money, any instrument (written 2026-12-24, before it was run)

User: "find me a better system than this. and make more money, doesnt matter which instrument we use."
**Where more money can come from.** Better stock picking is used up (40,000 rule combinations, none held up). What is left: (a) add things that make money at other times, (b) use borrowed money or futures
on top, (c) lose less in falls and spend that safety on (b). So these test how the money is used, not new stock rules.
**Base:** D = picks + gap-ups + gold, today's rules (`studies/recheck`, NSE prices, circuits, 0.3% a side). 2016 to 23 Dec 2026.

| | Idea | Setting written first (neighbours only to see if it is sturdy) | Costs |
|---|---|---|---|
| L | Borrow against D | 1.25x, 1.5x, 2x, reset monthly | 12% a year on the loan |
| G | Gold futures on top of D | +30%, +50% of the portfolio, always | 7% a year carry, 0.05% a side |
| H | Short Nifty futures against the stocks while the market is not in an uptrend | half and all of the stock value | earns 4% a year, 0.05% a side |
| B | Bitcoin, only while above its 100-day average, checked daily, next day's open | 10%, 20% of the portfolio (rest D), reset monthly; neighbours 50, 200 days, and always held | 0.5% a side |
| W | Short the 10 weakest of the 150 most traded stocks (12-month return, last month left out), monthly, futures on top of D | 30%, 50% of the portfolio | 0.1% a side, earns 4% a year |
| N | Spare cash half gold, half Nasdaq-100 (in rupees) instead of all gold | one setting | 0.1% a side |
| X | All that pass on their own, together, then borrowed up until the worst fall equals D's | 2016-22 decides the amount | as above |

**Choose on 2016-22 only:** a year at least 3 points above D and worst fall not below -30%; or same return within 1 point with a worst fall at least 5 points smaller (safety that can be spent in X).
**Check once on 2023-26:** still ahead of D by the same measure's direction (more a year, or smaller fall), worst fall not below -30%.
**Then break it:** double costs, 10 other starting months, after tax (stocks and futures 20-30%, crypto 30% with no loss set-off), and for B a Bitcoin that makes only a quarter as much.
**Known weaknesses, stated first:** Bitcoin and gold are known winners of these years. Borrowing is modelled without a forced sale inside a month; a margin call is reported if equity falls under 25% of holdings. D's own rules were built on these years.

## After the first run, before the combination (2026-12-24)
Passed on 2016-22: G +50% (35.1 / -27.6 against 31.9 / -28.2), B 10% (38.4 / -27.4), B 20% (44.4 / -29.1), and W +30% by a hair on the smaller fall (33.7 / -23.2). L, H and N failed.
W is left out of X for a reason that has nothing to do with its result: one stock-future lot is worth several lakh, so ten shorts of Rs 30,000 each can't be traded in a Rs 10 lakh portfolio. (It also lost 16% a year in 2023-26.)
X = 70% D, 20% Bitcoin rule, 10% cash as margin (5% a year), gold futures worth 50% of the portfolio on top. Then borrowed up on the D part until the 2016-22 worst fall equals D's.
Breakers: double costs; Bitcoin one day late; Bitcoin with a quarter of its average gain; gold futures that only earn their carry back; both at once; other starting months; tax (stocks 20.8% and futures 31.2% on each year's net gain, losses carried
forward; Bitcoin 31.2% on every winning trade, losses never set off).

## Outcome (2026-12-24)
X passes: 45.6 / -24.9 against 35.6 / -28.2; 2023-26 46.2 against 41.8, worst fall -20.2. After tax 36.2 against 28.6. With a quarter of Bitcoin's gain 37.1; with gold only earning its carry as well 31.1, below D. Borrowing 1.15x on the D part on top: 48.3 / -27.7. Behind D in 2026 (8.9 against 23.1).

## Follow-up: waiting money (user's idea, 2026-12-24)
Bitcoin part waits in a liquid fund: 46.0 / -24.5 (cash 45.6 / -24.8, 10-year bonds 45.9 / -24.4, gold 47.5 / -25.3). Liquid fund instead of gold for the stock system's spare money: 42.3 / -24.5, so gold stays there.
All of PLAN13 was rerun behind `checkdata.py` (gaps, wrong days, second source): no headline figure changed.
