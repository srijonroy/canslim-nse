# New money whenever a chosen stock can't be paid (written 2026-12-24, before any result)

User: "theres no limit of money, so its ok, if the system chooses we buy. dont matter where the money comes from".
A decision, not a search: one rule, no variants. `top_up`: a stock the rules pick (free slot, on the list or a gap-up, all rules as today) always gets a full slot, 10% of the portfolio's value; what is missing is new money.
Not changed: at most 10 stocks, 3 per industry, stops, gap-ups giving way, buys only in an uptrend.
Return = what one rupee became (time-weighted, `unit`), so added money is never counted as profit. Also shown: money put in and profit in rupees.
Reported for our system, picks + gap-ups + gold, strong jumps first, 80/20 and the new mix: 2016 to 23 Dec 2026 and from 1 Jan 2026, with and without, better or worse.

## Outcome of the first form, and the one correction (2026-12-24)
Slot = 10% of the whole portfolio incl. added money: returns 2016-26 almost the same (our system 20.6 against 21.5, picks + gap-ups + gold 36.1 against 34.9, strong jumps 38.2 against 38.1), but every top-up makes the next slot bigger: Rs 10 lakh needs Rs 1,169 crore of new money by 2026. Useless in practice.
Correction, chosen for the money it needs, not for its return, and written before its result: a slot is 10% of what the original Rs 10 lakh has become (`unit` x Rs 10 lakh). No further form is tried; this one goes into the app whatever its return is.

## Outcome, in the app since 2026-12-24 (`top_from` in paper.simulate and gapfill.simulate, `recheck/top_up.py`)
2016 to 23 Dec 2026, a year / worst fall, with new money (without): our system 19.5 / -22.4 (21.5 / -24.8); picks + gap-ups + gold 35.7 / -21.3 (34.9 / -29.2); strong jumps 37.4 / -20.0 (38.1 / -28.5); 80/20 32.5 / -17.9 (32.3 / -23.3); new mix 45.5 / -24.2 (45.4 / -25.3), Bitcoin a quarter 37.6, that and flat gold 31.6. Rs 10 lakh needed Rs 4.6 lakh more for our system, Rs 20 lakh for the other two, on about 10 days in 11 years.
From 1 Jan 2026 in the app, with (without): our system +26.9 (+31.6), picks + gap-ups + gold +26.0 (+34.9), strong jumps +28.3 (+33.2), 80/20 +19.0 (+26.1), new mix +8.0 (+14.0). Rs 2.4 lakh added in each stock system.
Portfolios since 30 September use it from the scan of 24 Dec on (paper.TOP_FROM); their past is unchanged. KRISHNADEF stays out of the main one because of the 10-stock limit, not money.
