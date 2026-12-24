---
title: Tender buybacks and following big buyers do not beat the index
date: 2026-12-20
status: Failed, dropped
tags: buyback, bulk deals, insider buying, mutual funds
takeaway: Buying before the record date of a tender buyback and tendering as a small shareholder made 1.9% a trade after costs on 63 buybacks since 2024, 0.4% less than the Nifty 500 over the same days. The best rule (premium 10%+, Rs 100 crore+) was 2.7% ahead, too little to tell from luck (t 1.5). Following one-way bulk-deal buyers since 2016 failed too - insiders beat 8 of 100 random runs, Indian funds 91, any institution 58.
source: canslim/studies/better_system/ (bulk.py, buybacks.py, buyback_fetch.py), data/tune/better-system/PLAN4.md and PLAN5.md
---
**Buybacks.** 15% of a tender buyback is reserved for holders of up to Rs 2 lakh, which looks like free money. It is not: the share price falls around the
offer. The stock itself lagged the Nifty 500 by 5.4% in about 31 days, which ate the premium.

| Rule, 2024 to Dec 2026 | Trades | Net gain a trade | Over the Nifty 500 | Without the best 3 |
|---|---|---|---|---|
| Every tender buyback | 63 | +1.9% | -0.4% (t -0.4) | -1.3% |
| Premium 10%+ | 47 | +1.6% | -0.7% (t -0.5) | -1.9% |
| Premium 10%+, Rs 100 crore+ | 27 | +5.4% | +2.7% (t 1.5) | +1.0% |

Acceptance figures are from ipoguru.in; my outcomes match that site's own in 40 of 43 trades. A first run showed +6% for the last rule; that was one wrong price
(Sharda Motor, a later share split), fixed with NSE's original prices. Before tax.

**Bulk deals** (2016 to 1 Oct 2026, one-way buyers, held 248 sessions, 40 slots): insiders 3.9% a year, Indian funds 9.4%, any institution 13.2% with a -61% worst fall;
Nifty 500 13.0%. The bar was 98 of 100 random runs. No older years were used. 747 days in the NSE feed are cut at 70 deals.
