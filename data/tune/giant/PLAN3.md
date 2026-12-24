# Better momentum, round 3: where the giant walks (sectors). Written 2026-12-21 before any result was seen

Reasoning: funds move money between whole sectors, and a stock's momentum is partly its sector's (Moskowitz-Grinblatt 1999).
Known here (sectortest.py, Oct 2026): strong groups stay strong for a few months (top fifth beats bottom fifth by ~4% per
3 months in every period); adding group strength to CAN SLIM did not help. Not tested: plain momentum inside strong sectors.

Mechanics and data as PLAN.md. Sector = the broader Screener industry (first entry of the industry path). Only stocks with a
label take part, so the baseline is re-run on the same pool: G0L = plain momentum on labelled stocks only.
Caveat fixed in advance: labels exist for ~65% of the most traded stocks in 2006-12 and 80-94% later; the missing ones are
mostly dead companies, so 2006-2015 flatters every candidate here, G0L included. Judge only against G0L.

Group strength at a month end = mean 12-1 month return of its members in the pool; groups with >= 3 members count.
 S1 filter: only stocks whose group is in the top third of groups; best 20 by G0 score, kept while in the best 40 of those
 S2 tilt:   score = G0 score + z-score of the group's strength (stocks in groups with < 3 members get no tilt: z = 0)

Choosing (2016-2026): qualify if return / worst fall beats G0L and return is no more than 2 points a year below G0L; pick
the best ratio. None: stop.
Bar (2006-2015): beat G0L in return / worst fall AND return >= Nifty 500, also at double cost and a day late.
