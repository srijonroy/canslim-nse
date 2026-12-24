# "Fails one rule should also be a criteria" (user's idea, 2026-12-24; written before the results)

The system has 8 rules: price trend, within 15% of the year's high, strongest 20%, quarterly profit +25%, sales, 3-year profit growth 15%, ROE 20%, net margin up. A one-miss stock passes 7 of 8, whichever one it misses.
Known before: taking a single rule away for good (big grid): ROE 25.4% a year / -38.6 against 35.8 / -27.6; sales 38.0 / -23.2; margin 38.4 / -26.2; 3-year 34.9 / -21.0; quarterly profit 33.9 / -28.9. Not known: the user's version, any one miss allowed.

**Table first:** one-miss stocks by the rule they miss, first trading day of each month 2016-2026, next open, 6 months, less the average liquid stock; 2016-22 and 2023-26.
**Four ways to use it, all fixed now, each in our own system and in picks + gap-ups + gold:**
  W1 one list: passes all or misses one, strongest first; held until it misses two or more rules on 3 scans running.
  W2 fill-in: full-pass stocks first, then gap-ups, one-miss stocks only in slots still empty; they make room for a full-pass stock (smallest gain sold first), same as gap-ups do.
  W3 only one-miss stocks, a portfolio of its own (no full-pass stocks, no gap-ups).
  W4 buy only full-pass stocks as today, but sell only after missing two or more rules on 3 scans running.
Everything else as today: 10 stocks, 3 per industry, 8% stop, buys in an uptrend, next open, 0.3% a side.
**Passes if** in both systems it makes more a year in 2016-22 and in 2023-26 than today's rules, and the worst fall is at most 2 points deeper (W3: judged against today's own system). Then: double costs, without its 5 best stocks, live code with the new-money rule, 100 runs with random stocks. No other version is tried.

## Outcome (2026-12-24, `studies/grid/one_miss.py`; "today" equals the grid engine exactly)
Table: one-miss stocks +5.1 points in 6 months (3,190 cases, t 2.5), full list +4.8. By missing rule: ROE +8.2, sales +9.0 (64 cases), 3-year growth +4.7, trend +4.6, margin -0.8, quarterly profit -1.0, strongest 20% -2.0, near the high -4.1.

| a year / worst fall | our own system | picks + gap-ups + gold |
|---|---|---|
| today | 20.4 / -26.1 | 35.8 / -27.6 |
| W1 one list | 14.8 / -49.0 | 22.7 / -42.5 |
| W2 fill-in | 16.0 / -46.5 | 25.1 / -44.3 |
| W3 only one-miss | 14.7 / -45.4 | 19.3 / -37.6 |
| W4 buy as today, sell after missing two | 21.7 / -34.7 | 37.8 / -31.2 |

All fail. W1 to W3 clearly: 40% of their buys end at the 8% stop (today 24 to 26%); in 2026 they did better (W1 +55 to +58%). W4 misses only on the worst fall in the gold system (3.6 points deeper, allowed 2): 16-22 32.8 against 30.3, 23-26 46.9 against 45.8, double costs 34.4 against 30.3, without its 5 best 29.1 against 28.9, better in 5 of 11 years. In our own system 16-22 is level and the fall 8.6 points deeper. Live code with new money and the random runs were not done, as nothing passed.

## W4 "sell later" in the live code with the new-money rule (2026-12-24, `studies/grid/sell_later.py`; today's rules reproduce the app exactly)
1 Jan to 23 Dec 2026, app lists: picks + gap-ups + gold +48.0% / -15.6 (today +26.0 / -15.9), our own system +48.9 / -7.2 (today +26.9 / -7.4); without CUPID +27.7 (+10.1) and +30.0 (+12.6). SBC and RPEL, held instead of sold and bought back, are Rs 1.9 lakh of the Rs 2.7 lakh extra.
2016 to 18 Dec 2026, grid data: gold system 34.5 / -25.0 against 33.1 / -19.4, own 19.2 / -32.5 against 18.3 / -22.9. **Up to the end of 2025 it was behind: 32.7 against 33.9, own 16.2 against 17.3**, and behind in 2021 to 2025 in 4 of 5 years. The whole advantage is 2026. Not adopted; the earlier line "ahead in both halves" hid this, because the second half contains 2026.
