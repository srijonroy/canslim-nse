# Who is buying? Bulk deals by insiders and funds (written 2026-12-20, before any return was looked at)

**Why it could pay.** Insider buys beat 99 of 100 random runs in 2016-2026 (I1) but have no unseen years: the structured feed starts
in late 2015 and older filings do not say "bought" or "sold". NSE bulk deals (over 0.5% of a company in a day) give the buyer's name and side for
older years too. A person who knows the company, or a fund that has researched it, putting in real money is information; the market may react slowly.

**Signals.** A one-way buyer: bought that day, sold less than 10% of it. Published that evening, so: buy at the next open. First signal in a
stock after 90 quiet days of the same kind.
- K1 insider: the buyer's name is in an insider filing for that stock on or before that day. 2016+: promoter, promoter group, director, key manager
  in the structured feed. 2012-2015: the name at the start of a filing under the insider or takeover rules, without funds, banks, insurers.
- K2 Indian funds: name has "mutual fund", "MF" or "insurance"; Rs 5 crore or more.
- K3 any institution: K2 plus foreign and other funds, trusts, pension money (name list fixed in `bulk.py`); Rs 5 crore or more.
Same book as I1, nothing tuned: 750 most traded, price Rs 20+, 40 slots, held 248 sessions, no stop, 0.3% a side, delisted = last price -50%.

**Choose on 2016 to 1 Oct 2026.** A signal goes on only if it (a) beats 98 of 100 random runs of similar-sized stocks on the same days
(98, not 95, because three are tried) and (b) beats the Nifty 500 with dividends.
**Check once on unseen years:** K1 on 2012-2015, K2 and K3 on 2006-2015 as far back as the data reach. Pass = beats 95 of 100 random runs and the Nifty 500.
At most the best K2/K3 is checked, plus K1. A signal that fails is dropped, not repaired.
Known gaps: the NSE feed cuts a day at 70 rows (747 days since 2016); names are matched as sets of words, so some insiders are missed.
