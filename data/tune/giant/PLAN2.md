# Better momentum, round 2: plan, written 2026-12-21 before any result was seen

User: "keep searching for a better momentum idea. use complex maths ... find patterns in charts."
Round 1 (PLAN.md) found that steady climbs do WORSE than plain momentum (G0) on NSE. G0's real weakness is not its
return (26.9% a year 2016-26) but its crashes: -78% worst fall in 2006-2015. Each idea below attacks one known cause.

Data, universe, mechanics and baseline G0: exactly as PLAN.md (20 stocks, month-end signals, next-open fills, 0.3% a side,
idle cash 0%, dead stocks kept). All measures use data up to the signal day only.

## Candidates (fixed)
 R1 residual momentum (linear regression). Each day, regress the stock's daily returns on the Nifty 500's over the past
    504 sessions to get its beta; residual = return - beta x market return. Score = sum of residuals over 12 months, last
    month left out, divided by their standard deviation. Why: plain momentum's winners are partly just high-beta stocks
    riding the market; when the market turns, they crash together. Residual momentum keeps the stock's own drive.
    (Blitz, Huij, Martens 2011.)
 A1 acceleration (second derivative). Fit log price = a + b t + c t^2 over 12 months, last month left out. Of the 60
    strongest by G0's score, the 20 with the largest c (trend bending upward). Why: round 1 says news-driven climbs carry
    on; a trend that is speeding up is one where new buyers are still arriving.
 H1 52-week high (anchoring). Score = close / highest close of the past 252 sessions; ties broken by G0's score.
    Why: people anchor on the old high and sell into it, so good news is priced in slowly until the high is cleared.
    (George and Hwang 2004.)
 V1 G0 with crash brake (volatility scaling). At each month end, the share in stocks = min(1, typical / recent), where
    recent = G0's own daily volatility over the last 126 sessions and typical = the median of that figure over all
    earlier month ends (no number chosen by hand). The rest is cash at 0%; moving money costs 0.3%.
    (Barroso and Santa-Clara 2015: momentum crashes come when its own volatility is high.)
 R1, A1 and H1 keep a held stock while it ranks in the best 40 (A1: best 40 of the 60).

## Rule for choosing (2016-2026)
A candidate qualifies if it beats G0 in return / worst fall over 2016-2026 AND its return is no more than 2 points a year
below G0's. Among those that qualify, pick the highest return / worst fall. If none qualifies, stop and adopt nothing.

## Bar (2006-2015, never used for any of these four)
The chosen one must beat G0 in return / worst fall on 2006-2015 AND make at least the Nifty 500's return, also at double
cost and when bought a day late. If it fails, say so and adopt nothing.
Afterthoughts reported but not part of the bar: the chosen one with V1's brake on top; each with half in gold.
