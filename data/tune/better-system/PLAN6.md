# The upgrades we missed (written 2026-12-20, before any return of these events was looked at)

PLAN5 (tender buybacks) FAILED: best rule +2.7% a trade over the Nifty 500, t 1.5 (bar 2); the other two lost to the index. Not checked on older years.

**Finding.** The upgrade signal reads the filing's one-line text. Since 2019 about 95% of rating notices say only "informed the Exchange about Credit
Rating"; the direction is in the attached PDF. Those upgrades were never in any test, so they are unseen events, even in years already used.

**New events.** Every NSE rating notice from 2016 to 1 Oct 2026 whose text does not say "upgrad", for a stock among the 750 most traded at Rs 20+ that day
(the universe of R1). The PDF is read by fixed rules (`rating_pdfs.py`): an upgrade is a statement that a rating was upgraded, or was revised from a lower
to a higher grade. Outlook changes alone, "could be upgraded if", and rating history do not count. A sample of 60 is read by hand, without prices, before
the test; the rules may be corrected for reading errors only, never for returns. First upgrade in 180 days counts, as in R1. A new event within
180 days after one that R1 already had is not new.

**Test N1, the main one:** only the new events, R1's rules unchanged (buy next open, 20 slots, held 248 sessions, 0.3% a side, delisted -50%).
Pass: beats 95 of 100 random runs of similar-sized stocks on the same days, and the Nifty 500 with dividends. One try.
**If N1 passes:** N2 = all upgrades, old and new, in the place of the old ones in R4 (idle money in gold, half momentum + gold). It replaces the signal of the
experimental paper portfolio only if its return is higher than R4's 22.5% (study code) without a worst fall deeper than -28%.
**If N1 fails:** the upgrade edge is weaker than thought, and that is reported as such, including for the running paper portfolio.

**Added before any return was looked at (2026-12-20).** NSE's links to PDFs only start in 2018, so N1 and the Nifty 500 are both measured from the day of
the first new event, not from 2016, in the real and in the random runs. Reading check without prices: of 40 flagged notices 38 reported an upgrade, the
2 errors were fixed; of 30 unflagged ones that contain the word, none was a missed upgrade.

**Second note, still before any return (2026-12-20).** The 2016 to mid-2018 notices exist after all, as ZIP files with PDFs inside, many of them scans. They are
included; scans are read with Windows' text recognition (`ocr.ps1`, first 3 pages). The start rule stays: measured from the day of the first new event.
Order from here: read everything, check 60 verdicts by hand without prices, then run N1 and its 100 random runs once.

**Third note, still before any return (2026-12-20).** All notices read: 9,454, of which 13 stayed unreadable and 6 no longer exist on NSE. The hand check of 60 found
about 10 wrong (outlook-only notices, blank form templates, "upgraded software", one downgrade), and the unflagged side had missed upgrades that began "we would
like to inform". The rules were corrected for these reading errors, all changed verdicts were read, and a fresh sample of 60 had 59 right. Reader frozen: 1,381 upgrades.

**RESULT: FAILED.** N1 made 10.0% a year, worst fall -71%; Nifty 500 13.5% / -38%; random stocks median 13.0%, N1 beat 14 of 100. N2 was not run.
