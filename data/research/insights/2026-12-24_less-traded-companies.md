---
title: Companies that trade less than Rs 3 crore a day
date: 2026-12-24
status: Limit stays at Rs 3 crore
tags: liquidity, small companies, costs, universe
takeaway: The scan ignores stocks that usually trade under Rs 3 crore a day. They are not worse companies: those near their highs with strong prices rose 4 to 5 points more over the next 6 months than bigger ones, before costs. But letting them into our portfolio did not help in both periods - better in 2016-22, worse in 2023-26, at every lower limit tried. Good as a place to look, not as picks.
source: canslim/studies/recheck/less_traded.py, data/tune/better-system/PLAN12.md (pass marks written before the run)
---
**What we miss.** On 23 Dec 2026, 352 stocks trade Rs 1-3 crore a day and 359 trade Rs 25 lakh to 1 crore. We have earnings for 516 of these 711, but September results for only about 72, because the nightly run refreshes only the stocks it scans.

**Lower limits, all other rules the same.** 2016 to 15 Oct 2026. Costs a side: 0.3% above Rs 3 crore, 0.6% for 1-3 crore, 1% for 25 lakh to 1 crore, 1.5% below. No buying at the upper circuit, no selling at the lower.

| Limit | Our system: a year | 2016-22 | 2023-26 | worst fall | Picks + gap-ups + gold: a year | 2016-22 | 2023-26 | worst fall |
|---|---|---|---|---|---|---|---|---|
| **Rs 3 crore (now)** | 21.0% | 15.9% | 30.9% | -24.9% | 35.4% | 31.9% | 41.9% | -28.2% |
| Rs 1 crore | 19.3% | 15.3% | 27.0% | -28.2% | 34.8% | 31.7% | 40.3% | -25.8% |
| Rs 50 lakh | 21.7% | 20.1% | 24.2% | -28.7% | 35.9% | 35.4% | 36.3% | -20.8% |
| Rs 25 lakh | 24.3% | 23.2% | 26.1% | -28.3% | 38.4% | 38.6% | 37.7% | -24.2% |
| Rs 10 lakh | 24.0% | 22.7% | 25.9% | -31.5% | 39.3% | 41.1% | 35.6% | -25.0% |

To pass, a limit had to be ahead in both periods for both systems. None is. At Rs 25 lakh, the less-traded buys averaged +8.2% each in 2016-22 and -1.6% in 2023-26 (49 buys), and without its 3 best less-traded stocks our system falls from 25.8% to 21.3% a year.

**Only the less-traded (Rs 25 lakh to 3 crore) as a portfolio.** Our rules alone: 8.9% a year against 11.7% for the Nifty 500, as only 2 stocks a day pass and the money mostly sits idle. With gap-ups and gold it makes 28.5%, but gold in the empty slots alone made 17.7%, and the same setup above Rs 3 crore made 37.1%.

**Why there is still something in it.** Price rules only (strong, near the high, rising), dead companies included, next 6 months, average of the months: 17.2% against 11.8% in 2016-22 and 19.8% against 15.5% in 2023-26. That is before costs, which are about 1 point higher for a buy and a sell, and the lead is not certain (it depends on which months are counted).

**Today (23 Dec 2026).** Of the 40 strongest less-traded names near their highs (3 are funds, not companies), judged on earnings fetched on 24 Dec, one passes every rule: **NINSYS** (Rs 1,389.5, about Rs 88 lakh a day, up 241% in a year, P/E 71; September quarter: profit +34%, sales +16%). Eight miss only the ROE rule: PANACHE, MANAKSTEEL, UYFINCORP, UNITEDPOLY, NGIL, SANGAMIND, HMVL, MODIS. Names to look at, not picks.

**Corrected later on 24 Dec:** the table uses the index with its missing sessions filled in; the paragraphs around it are from the first run, whose figures differ by a point or two. The verdict is the same.

**Limits of this test.** Less-traded companies that died have no earnings figures here, so they are missing from the portfolio tests, which flatters the lower limits. The spread costs are assumptions; an estimate from daily highs and lows gives 0.5% to 0.6% a side for these stocks.
