# Riding the giant: plan, written 2026-12-21 before any result was seen

User, 2026-12-21: "think of the market as a giant, we sit on its legs and it takes us with it" - find momentum that carries us.

## Where the money comes from (the reasoning, before any test)
The giant is big money: mutual funds (monthly SIP inflows), insurers, foreign funds. A big buyer cannot buy a 1-2% stake in a
day without pushing the price up against itself, so it buys a little every day for weeks (Kyle 1985: the informed trader's best
play is to spread orders so the price creeps up steadily). Its footprint is a climb made of MANY SMALL UP DAYS, and while it is
still buying the climb continues. A climb made of a few big jumps is news everyone saw at once: no hidden buyer is left to
carry it on. (Da, Gurun, Warachka 2014, "Frog in the Pan": continuous momentum lasts, jumpy momentum fades.)

So the test: among stocks that have risen, prefer the ones that rose steadily.

## Data and mechanics (same as data/tune/other-system/PLAN.md, nothing changed)
NSE bhavcopies 2005 to 1 Oct 2026 incl. dead stocks; 300 most traded, price >= Rs 20, 1 year of history, EQ. Month-end
signals, next-open fills, 0.3% a side, idle cash 0%, delisted while held: last price then -50%. 20 stocks, equal weight.

## Measures (all from data up to the signal day; window = 12 months, last month left out, like momentum)
- ID, "how jumpy": sign(12-1 month return) x (share of down days - share of up days). Lower = steadier.
- Drift quality: slope of log price on time x R-squared of that line, same window.

## Candidates (fixed)
 G0 plain momentum = M1 of the earlier plan (baseline)
 G1 frog: of the 60 best by M1 score, the 20 with the lowest ID; a held stock stays while it is in the best 40 of those 60
 G2 drift: rank by slope x R-squared, 20 best, kept while in the best 40
 G3 blend: M1 score + z-score of (-ID), 20 best, kept while in the best 40

## Rule for choosing (2016-2026, already seen many times for momentum)
Among G1-G3, those that beat G0 in return in at least two of 2016-19, 2020-22, 2023-26 and over the whole period; pick the
highest return / worst fall. If none, stop: steadiness adds nothing here.

## Bar (2006-2015: never used to choose any steadiness rule; G0's figure there is already known, 17.4% / -78%)
The chosen one must beat G0 in return AND in return / worst fall on 2006-2015, also at double cost and when bought a day
late. If it fails, say so and adopt nothing. Results go to data/tune/giant/; whatever happens, one insight note.
If it passes, it REPLACES the stock half of momentum + gold; it is not a new extra system (user, 2026-12-21: one system).
