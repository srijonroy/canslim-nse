# Something better than CAN SLIM and momentum + gold: plan, written 2026-12-20 before any result was seen

**Where the money should come from.** (1) Investors react too slowly to strong results: the stock jumps and keeps drifting.
(2) Momentum. (3) Gold moves apart from stocks. Each held up on its own before; never combined on data with dead stocks.

**Data.** The price panel of studies/other_system (NSE files 2005 to 1 Oct 2026, dead stocks included). Results dates: NSE filings
from 2012. Before 2012 no dates exist, so a jump counts only inside results seasons (10 Jan-15 Feb, 10 Apr-31 May,
10 Jul-15 Aug, 10 Oct-15 Nov). No fundamentals, so the stale-growth bug cannot touch it.
CHOOSE on 2016-2026 (used many times). CHECK ONCE on 2006-2015. Jumps were never tested there. Momentum and gold were (yesterday),
so only the jump part of that check is really unseen; 2012-2015 (real dates) is the cleanest part.

**Jump rule, copied unchanged from canslim/gapfill.py:** on the first session on/after the results or the next one: open 3%+ up,
close 7%+ up, traded value 3x its 50-day average. Buy next open. Sell after a close 8% below the buy price or 25% below the
highest close; no new buy for 10 sessions. Stocks: 500 most traded, price >= Rs 20, EQ series. Too many: best 6-month return first.
Cost 0.3% a side, idle cash 0%, delisted while held: last price - 50%.

**Candidates (fixed):** B1 jumps, 10 slots. B2 jumps, 20 slots. B3 B2 with idle money in gold. B4 half B2, half momentum (20 stocks).
B5 a third each in B2, momentum, gold. Mixes are rebalanced monthly.

**Choose:** highest return a year among those that beat the Nifty 500 (with dividends) in 2016-19, 2020-22 and 2023-26 and have a
smaller worst fall than it.
**Pass mark on 2006-2015:** more return AND a smaller worst fall than the Nifty 500, more return than momentum + gold (15.2%), and
ahead of the Nifty 500 in 2012-2015 alone; still ahead of the Nifty 500 at double cost and bought a day late.
Also shown: the Nifty500 Momentum 50 and Midcap150 Momentum 50 indices. If it fails, say so and adopt nothing.
