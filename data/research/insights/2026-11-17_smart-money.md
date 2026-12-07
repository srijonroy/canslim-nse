---
title: Who makes good profits? Do the best bulk-deal buyers stay the best?
date: 2026-11-17
status: Tested
tags: smart money, bulk deals, block deals, investors, persistence, luck
takeaway: 3682 named buyers with 5817 fresh buys of NSE main-board stocks (2016-Oct 2026). 2022+: 2016-21's top 20% (8 names) median 12-month excess -19.9% and 26.0% of buys beat Nifty 500, vs -13.6% / 37.1% for the others; rank correlation between periods 0.00 (17 names active in both). skill does NOT persist: 2016-21's best buyers did not beat the rest by the bar afterwards.
source: canslim/experiments/smart_money.py, data/tune/smart-money/results.csv
---
**Question.** Among the named buyers in NSE bulk and block deals, who picked stocks that went on to beat the market - and did 2016-21's best buyers keep doing it from 2022 on, or was it luck?

**Method.** * names normalised (upper case, punctuation removed)
  * round trips dropped: a name that bought AND sold the same stock on the same day (market makers / HFT desks)
  * names where more than 30% of deal-days are round trips are dropped entirely (prop / arbitrage desks)
Events: a name's FRESH buy of a stock - net buying that day, no buy of that stock by that name in the previous 180 days.
Entry: next session's open after the deal date (the deal list is public that evening). Outcome: return after 6 and
12 months minus Nifty 500 over the same days. Only stocks with an NSE main-board price file (SME stocks have none).
Skill period 2016-2021 (12-month outcomes end by 2022); check period 2022 onwards (events with a full 12 months).

**Skill check**

| group | names | names active 2022+ | buys 2022+ | median 12m excess % | buys beating Nifty % |
|---|---|---|---|---|---|
| top 20% of 2016-21 (by median 12m excess) | 8 | 6 | 50 | -19.9 | 26.0 |
| other names with >= 5 buys in 2016-21 | 31 | 17 | 159 | -13.6 | 37.1 |
| every named buyer 2022+ | 1462 | 1462 | 2271 | -10.6 | 42.4 |

**Top 25 names, 2016-21 (median 12-month excess, >= 5 fresh buys)**

| who | buys | stocks | med12 | mean12 | beat | q |
|---|---|---|---|---|---|---|
| TATA SONS PRIVATE LIMITED | 5 | 4 | 1.05 | 0.86 | 0.8 | 1.0 |
| ANTARA INDIA EVERGREEN FUND LTD | 5 | 4 | 0.964 | 1.03 | 0.8 | 0.974 |
| AUTHUM INVESTMENT INFRASTRUCTURE LIMITED | 6 | 6 | 0.256 | 0.813 | 0.667 | 0.949 |
| VANDERBILT UNIVERSITY | 6 | 5 | 0.253 | 0.229 | 0.833 | 0.923 |
| HDFC MUTUAL FUND | 14 | 14 | 0.191 | 0.123 | 0.643 | 0.897 |
| GIRIK WEALTH ADVISORS PRIVATE LTD PMS | 5 | 5 | 0.146 | 0.385 | 0.6 | 0.872 |
| THE VANGUARD GROUP INC A C VANGUARD EMERG MKTS STOCK INDEXFD A SERIES OF V I E I F | 37 | 37 | 0.094 | 0.25 | 0.568 | 0.846 |
| NOMURA INDIA INVESTMENT FUND MOTHER FUND | 9 | 9 | 0.085 | 0.069 | 0.556 | 0.821 |
| M S MENTOR CAPITAL LIMITED | 5 | 4 | 0.072 | 0.199 | 0.6 | 0.795 |
| UBS PRINCIPAL CAPITAL ASIA LIMITED | 5 | 4 | 0.048 | 0.07 | 0.6 | 0.769 |
| RAMLAL KANWARLAL JAIN | 5 | 5 | 0.025 | -0.008 | 0.6 | 0.744 |
| SATPAL KHATTAR | 5 | 4 | -0.004 | -0.036 | 0.4 | 0.718 |
| AMANSA HOLDINGS PRIVATE LIMITED | 11 | 9 | -0.019 | 0.08 | 0.455 | 0.692 |
| KIFS ENTERPRISE | 9 | 9 | -0.041 | 0.241 | 0.444 | 0.667 |
| KACHOLIA ASHISH | 5 | 5 | -0.048 | -0.13 | 0.2 | 0.641 |
| MORGAN STANLEY ASIA SINGAPORE PTE | 6 | 6 | -0.05 | -0.035 | 0.5 | 0.615 |
| SOCIETE GENERALE | 18 | 17 | -0.05 | -0.104 | 0.444 | 0.59 |
| PORINJU V VELIYATH | 5 | 5 | -0.065 | 0.11 | 0.4 | 0.564 |
| RELIANCE MUTUAL FUND | 12 | 11 | -0.076 | 0.052 | 0.417 | 0.538 |
| MANGLAM FINANCIAL SERVICES | 5 | 5 | -0.077 | 0.432 | 0.4 | 0.513 |
| INTEGRATED CORE STRATEGIES ASIA PTE LTD | 16 | 14 | -0.086 | 0.137 | 0.438 | 0.487 |
| SMALLCAP WORLD FUND INC | 7 | 7 | -0.105 | -0.153 | 0.286 | 0.462 |
| LTS INVESTMENT FUND LTD | 8 | 8 | -0.111 | -0.036 | 0.375 | 0.436 |
| THE VANGUARD GROUP INC A C VANGUARD EMERG MKTS STOCK INDE | 10 | 10 | -0.116 | -0.077 | 0.3 | 0.41 |
| NIPPON INDIA MUTUAL FUND | 5 | 5 | -0.119 | 0.039 | 0.4 | 0.385 |

Caveats: NSE bulk/block deals only (a trade of 0.5%+ of a company's shares in a day; slow buyers never appear); BSE deals not included; SME stocks have no price file; a name can be a person, a fund or a broker account.

**Decision.** skill does NOT persist: 2016-21's best buyers did not beat the rest by the bar afterwards
