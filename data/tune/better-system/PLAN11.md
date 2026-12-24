# Independent check of the main findings, and four new experiments (written 2026-12-23, before any of it was run)

User: "i want you to independently verify our findings. and launch new experiments".

## Part 1: the check (`canslim/studies/recheck/`, imports nothing from canslim)
Claims: A our system 20.4% a year / -26.1%; D picks + gap-ups + gold 35.8% / -27.6% (2016 to 18 Dec 2026).
**V1 Rebuild.** Prices from NSE's own daily files (the app uses Fyers), splits from NSE's own previous close, renamed stocks joined by ISIN, gold from
the same files, Nifty 500 from niftyindices.com, own code for earnings figures, market state, gap-ups and trading. Simplified on purpose: no
half-yearly spreading, no quarter worked out from yearly totals, no BSE-only companies. **Confirmed** if A and D are each within 4 points a year of the
claim, D is ahead of A in all three periods, and worst falls are within 6 points. Otherwise the difference is traced to its cause before anything else.
**V2 Fills.** Every buy and sell price of the rebuilt D against the app's prices for the same day.
**V3 Do gap-ups pick better stocks, or do they only fill empty slots?** 200 random runs (random liquid stocks on the same days), not 20. Holds if gap-ups beat 95%.
**V4 Luck.** Month-block bootstrap: chance that D is not ahead of A, of B (A + gold), of the Nifty 500.
**V5 Live portfolios.** Paper trades and values recomputed from the stored scans with NSE's official opening and closing prices.
**V6 Dead stocks.** The rebuild sees stocks that later died. Gap-ups in dead stocks (results dates exist for them, earnings figures don't) are allowed in: does D hold up?

## Part 2: experiments. Every one uses data or a question not used before
**E1 Delivery.** NSE publishes how many of each day's traded shares were really taken home (MTO files, 2006 on). Never used in this project.
Idea: a jump on results where buyers keep the shares is funds building a position; one made of day trading should fade.
Measure, fixed now: X = delivered shares on the jump day / average delivered shares of the 50 sessions before. Nothing else is tried as the main measure.
  - Events: all results jumps on NSE files incl. dead stocks. Return after the next open minus the median stock of the same size, 21 / 63 / 126 sessions,
    top third against bottom third of X (thirds within each year). 2012-15 was never used for this. **Pass:** top minus bottom positive at 63
    sessions in 2012-15, 2016-22 and 2023-26, and t of at least 2 over all years.
  - Portfolio, only if the events pass: D with gap-ups ranked by X instead of RS, and D with only gap-ups above the median X of the jumps before that day.
    **Pass:** more a year than D in 2016-22 and in 2023-26, worst fall no more than 3 points deeper, also at double costs.
  - Same for picks: X10 = delivered shares of the last 10 sessions / last 50, on the day a stock joins the list. Events only.
**E2 Gold only while gold rises.** Idle cash in gold only when gold closed above its 200-day average, else 6% a year (liquid fund). Textbook rule, no
other length tried for the decision (100 and 300 shown for sturdiness only). **Pass:** gold alone, in rupees, has a shallower worst fall and a higher Sharpe
than always-gold in both the years before 2016 and after; and D with it has a worst fall no deeper and at most 1 point less a year.
**E3 A promoter sells a block to funds (RPEL today).** Block/bulk deals 2016-26 in which one side sells 1%+ of the shares and funds or insurers buy, with the
seller a promoter in the insider-trading filings of that week. Return after that day's close minus same-size median, 21 / 63 / 126 sessions. For information:
**it matters** only if the 63-session median has the same sign in 2016-20 and 2021-26 and |t| is at least 2.
**E4 No new buys just before results.** A skips CAN SLIM buys when the results come within 5 sessions (companies announce the date about a week ahead).
**Pass:** more a year or a shallower fall by 2 points in both 2016-22 and 2023-26, and not worse than the base by 1 point a year in either.

**Weakness, stated first:** 2016-26 has been used for hundreds of tests, so a pass there alone means little. Weight goes to 2012-15 (E1) and to gold before 2016 (E2).
Four ideas are tried: one passing by luck is not unlikely. Nothing in the live system changes without the user's yes.

## Addendum (2026-12-24, after E1's first result, before this was run): share kept, on 2006-15
E1's main measure failed. The side view (share of the jump day's volume that was delivered) was positive in 2016-22 and 2023-26 (high third minus low third
+4.2 and +4.5 points at 63 sessions, t 2.4) but negative in 2012-15 on only 55 events. That is an idea found in the data, so it needs years it was not found in.
**Test:** jumps on NSE files 2006 to 2015 incl. dead stocks, 500 most traded stocks, price 20+, in the four results seasons (no results dates exist before
2012; same season windows as `better_system/jumps.py`). Same thirds within each year, same excess return. **Pass:** high minus low positive at 63 sessions with
t of at least 2 over 2006-15, and positive in both 2006-10 and 2011-15. Only then: D with gap-ups ranked by share kept, bars as in E1. One try, no other cut.

## Outcome (2026-12-24)
V1 confirmed (D 37.9 / -26.2, A 22.4 / -24.5). V2 partly done: daily price changes compared, not the backtest's fills one by one. V3 passed (200 of 200). V4: D not ahead of A 0.0%, of gold alone (B) 13.5%. V5 passed. V6 holds (37.9 / -26.8).
E1 failed (main measure t 0.4; side measure failed on 2006-15). E2 failed. E3 not consistent enough to act on. E4 failed. Details: `data/research/insights/2026-12-24_*.md`.
