---
title: Can we find companies like Laurus or Wockhardt?
date: 2026-12-24
status: Tested; no rule change
tags: ROE, turnaround, big winners, Laurus Labs, Wockhardt
takeaway: Companies like Laurus (strong price, fast profit growth, but ROE under 20%) beat the average stock by 8.2 points in 6 months, so the ROE rule does shut out good companies. But letting them into our system makes its worst falls much deeper, and as a basket of their own they do little better than any stock with a strong price. Companies like Wockhardt (strong price, weak or no profit) show no edge.
source: canslim/studies/grid/fresh_roe.py, laurus_basket.py, data/tune/better-system/PLAN19.md (written before the runs)
---
| Bought on the first trading day of a month, 2016 to 2026 | cases | extra over the average stock, 6 months | up 50%+ | down 20%+ |
|---|---|---|---|---|
| Laurus type: only ROE fails | 1,874 | **+8.2** | 19% | 14% |
| Our full list | 808 | +4.8 | 14% | 19% |
| Any company passing the price rules | 7,841 | +5.1 | 15% | 16% |
| Wockhardt type: weak or no profit | 643 | +1.8 | 13% | 18% |
| Any liquid company | 67,931 | 0 | 10% | 16% |

**Big winners.** 739 of 9,978 stock-starts doubled within 12 months. 71% of them passed the price rules in the first half of that year, only 9% were on our list. But of all companies that passed the price rules, 15% doubled; of all on our list 14%.

**Fresher ROE** (last four quarters instead of last year): picks + gap-ups + gold 35.6% a year, worst fall -34.1%, against 35.8% and -27.6%. Our own system 22.8% and -35.9% against 20.4% and -26.1%. Fails.

**A basket of the Laurus type**, held 6 months: 23.7% a year, worst fall -27.9%. Any company with a strong price, held the same way: 22.1% and -31.2%. Nifty 500: 12.3% and -38.3%.

Delisted companies are missing from this data, which flatters the weaker companies most.
