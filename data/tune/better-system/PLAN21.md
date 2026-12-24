# Leading stocks from the strongest sectors: would it have improved our systems? (user, 2026-12-24; written before the results)

Sector = Screener's industry (58 of them now), strength = average RS of its liquid stocks, ranked daily against the others (5+ stocks), as on the Sectors page. Strong = top fifth. Leader = among the 3 highest RS in its sector.
Known before: group strength as a ranking tilt changed little (2026-10-14, older data and rules); "top industry groups" as a rule left about 1 stock; momentum stocks from strong sectors only: better 2016-26, worse 2006-15.

**Table first:** 6 months after the first trading day of each month, less the average liquid stock: our list in strong / other sectors; our list's sector leaders / not; stocks passing the price rules that are leaders of strong sectors / not.
**Five ways, all fixed now, in our own system and in picks + gap-ups + gold:**
  S1 buy from our list only stocks of strong sectors. S2 our list, stocks of strong sectors first, then the rest. S3 buy from our list only sector leaders (any sector).
  S4 no earnings rules: leaders of strong sectors that pass the 3 price rules; sold after missing a price rule on 3 scans running.
  S5 our list plus leaders of strong sectors that miss exactly one rule (like Laurus), strongest first; sold after missing two rules on 3 scans running.
All else as today. A stock without a sector counts as not strong and not a leader. Gap-ups are untouched.
**Passes if** in both systems, up to the end of 2025, it makes more a year than today's rules, also in 2016-20 and in 2021-25, with a worst fall at most 2 points deeper. 2026 is shown apart, as it has been looked at a lot. A pass then needs: double costs, without its 5 best stocks, and better than 95 of 100 runs in which sector strengths are dealt out to the wrong sectors.
Weak spots known now: today's sector labels are used for the past, and delisted companies are missing.

## Outcome (2026-12-24, `studies/grid/sector_leaders.py`; 100 missing labels filled first; test strengths against the app's own on 18 Dec: correlation 0.99)
2016-25, a year / worst fall (2026 apart):

| | our own system | picks + gap-ups + gold |
|---|---|---|
| today | 18.8 / -26.1 (+34.6) | 35.4 / -27.1 (+36.7) |
| S1 only strong sectors | 4.9 / -18.7 (+3.3) | 24.1 / -27.7 (+16.3) |
| S2 strong sectors first | 19.6 / -24.9 (+24.1) | 36.3 / -28.6 (+38.1) |
| S3 only sector leaders | 18.1 / -28.4 (+34.2) | 35.5 / -32.3 (+41.4) |
| S4 leaders, price only | 9.1 / -48.3 (+28.1) | 17.2 / -45.2 (+26.9) |
| S5 list + leaders that miss one | 17.1 / -42.5 (+75.2) | 29.0 / -43.5 (+76.5) |

None passes. S2 is behind in 2016-20 in the gold system (33.5 against 34.7) and is luck-sized: with the sector strengths handed to the wrong sectors it beats 77 and 76 of 100 runs (95 needed). Without its 5 best stocks 12.7 and 30.5 against 13.1 and 31.0.
Table, extra over the average stock in 6 months: our list in strong sectors +2.1 (213 cases), in other sectors +5.8 (595); leaders of strong sectors passing the price rules +4.2, leaders of other sectors +5.8. Our list holds 6.6 stocks a day, 1.8 of them in strong sectors; 5.6 are already leaders of their sector.
