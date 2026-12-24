# US stocks (written 2026-12-24, before any result)

User: "what about us stocks ... first test us stocks" (not in the app yet).
**Data first.** Alpaca daily prices, all US companies, 2016 to 10 Dec 2026. Faults found before testing: (1) companies that failed or were bought are missing from its list (Silicon Valley Bank, Bed Bath, Rite Aid, Sears, JC Penney): filled in by the ticker they had at
the time, from FINRA's daily lists; (2) spin-offs booked as splits: raw and adjusted moves are compared each day and the wrong one dropped. No test runs until `check_us.py` passes. Dividends are not included (about 1% a year, against us).
**No earnings data**: the SEC refuses downloads without a contact address. So these are the price and volume parts of our rules. To be fair, the Indian system is also run without its earnings checks, to see what those are worth.

| | Idea | Setting, fixed now |
|---|---|---|
| U1 | Our system on US stocks (same engine: 10 stocks, 8% stop, sold after 3 failing days, buys only in an uptrend, next open), price rules only | $20m+ traded a day, price $10+, within 15% of the year's high, above rising 50- and 200-day averages, strength in the top 20% |
| U2 | U1 + gap-ups in empty slots (opens 3%+ up, closes 7%+ up, 3x volume) | as in India, without the results date |
| U3 | 20 strongest US stocks (12 months, last month left out) of the 500 most traded, monthly, only while the S&P 500 is above its 200-day average | neighbours: 10, 40 stocks; no market rule |
| U4 | Nasdaq-100 fund, simply held | the bar for U1-U3: stock picking must beat it |
| U5 | 2x Nasdaq fund only while the Nasdaq-100 is above its 200-day average, else cash | neighbours 100, 150, 250 days; 3x; checked on 1986-2015, never looked at |

Costs: 0.15% a side on US stocks, 0.1% on funds, 1% on money moved between India and the US. All in rupees. US closes count on the next Indian day.
**A US piece passes** if it beats U4 a year in 2016-22 and in 2023-26 (U5 also in 1986-2015).
**It earns a place** if 30% of it (rest D, or rest of the mix X) gives more a year than without it in both halves with a worst fall at most 2 points deeper, or a worst fall at least 3 points smaller for at most 1 point less a year.
**Then break it:** double costs, one day late, without its 3 best stocks, starting months, after tax (US gains 31.2%).
**Note before running:** prices start in January 2016 and the rules need a year of history, so U1-U3 run from January 2017; "2016-22" means 2017-22 for them. No industry list for US companies, so the limit of 3 per industry is off in the US run (and in the Indian price-only run it is compared with).
A company that stops trading: sold at its last price (takeover), or worth nothing if it had lost over 30% in its last 60 days and ended under $5, or was a failed bank. Mixes with a US part pay 1% on everything moved at the monthly reset.

## Outcome (2026-12-24)
U1 11.7 / -57.7, U2 7.9 / -66.5, U3 7.0 / -59.9 (no market rule 21.7 / -59.1), U4 22.3 / -30.5, U5 31.2 / -40.3 but 9.5 against 12.4 in 1986-2015. U1-U3 fail against U4, U5 fails on the unseen years.
30% in D (37.9 / -28.2): Nasdaq fund 33.6 / -24.0, 2x 37.0 / -26.3, 20 strongest 35.0 / -26.1, our rules 30.8 / -25.3. In X (47.8 / -24.9): 41.1, 44.4, 42.3, 38.5. None earns a place, so the breakers were not run.
Checks: 500 US stocks equally 10.4 against RSP 11.3; 40 strongest 16.5 against MTUM 14.3 and SPMO 17.6. India, price rules only: 20.1 / -64.0; with earnings checks, no gold 25.2 / -24.8.
