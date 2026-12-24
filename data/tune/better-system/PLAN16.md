# Which sign identifies momentum? (written 2026-12-24, before any result)

User: "switching makes it worse. so is there a way to identify momentum". This measures signs, it does not pick a new system.
Every liquid NSE stock incl. dead ones, 2016 to 23 Dec 2026. Bought at the next open after the sign; return over 1, 3, 6 months less the average liquid stock over the same days. State signs are read on the first trading day of a month, events on their own day.
Signs, fixed now: (1) top 10% over 12 months, last month left out; (2) top 10% over 6 months, last month left out; (3) top 10% last month; (4) first new 1-year high in 60 days; (5) first close above the 200-day average in 60 days; (6) up 5%+ on 3x volume, no results;
(7) results gap-up (our rule); (8) just turning strong: strength rank under 50 a month ago, 80+ now; (9) our price rules alone; (10) our full list (price + earnings); (11) 7 while already in the strongest 20%; (12) 7 while not yet in the strongest 20%.
A sign counts as working if it beats the average stock over 3 months in 2016-22 and in 2023-26 and t is above 2 (monthly averages, overlap allowed for).
Also shown: chance of +30% in 3 months, chance of -20%, against any liquid stock. And for whole assets: the next month's return above and below the 100- and 200-day average.

## Outcome of the measurement (2026-12-24)
More than the average liquid stock over 3 months: results gap-up in an already strong stock +6.9% (168 cases, 16-22 +7.9, 23-26 +6.5, t 2.2), any results gap-up +4.6 (t 3.6), not yet strong +3.9 (t 2.9), our list +4.1 (t 1.7), our price rules +3.3 (t 3.4), strongest 10% over 12 months +2.8 (t 3.0), 1-year high +1.5 (t 3.0).
Do not work: first close above the 200-day average -1.9, volume jump without results -0.5, just turning strong +0.1 (t 0.5).

## One follow-up, written before its result
Our system gives gap-ups only the empty slots. F1: gap-ups in stocks already in the strongest 20% are bought before the list's new stocks. F2: F1, and if no slot is free the holding with the smallest gain since it was bought is sold for them. Passes if it makes more a year than D in 2016-22 and in 2023-26, worst fall at most 2 points deeper. No other version is tried.

## Outcome of the follow-up (2026-12-24)
D 35.6 / -28.2 (16-22 31.9, 23-26 41.8). F1 36.3 / -28.5 (34.5, 39.1): fails 2023-26. **F2 38.4 / -27.5 (34.8, 44.6): passes.** Breakers in `strong_gaps_break.py`: none broke it; 0 of 100 random runs as good. All of the gain is from 2020 on. Not live: waits for the user's yes.

## In the app (2026-12-24, user: "yes sir")
`canslim/strongjump.py`, view "Strong results jumps first", sixth system in `sidebyside`. Live code on the test data (`strong_gaps_live.py`): 38.1 / -28.5 (34.0, 45.3) against 34.9 / -29.2 (30.8, 42.1) without the rule.
From 1 Jan 2026 in cash: +33.2% / -15.1% against +34.9% / -15.5%. 66 of 121 strong jumps since 2016 sold within 3 trading days (average +0.0%), the others +8.5%. Observed after the test; no new version tried.
