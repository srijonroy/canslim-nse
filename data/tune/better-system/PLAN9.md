# Our picks + earnings gap-ups + gold (written 2026-12-23, before it was run)

User: "make it something which can make me money". Each part passed on its own before; never tested together on the gap-filled data.
**Versions, live code, 2016 to 18 Dec 2026, idle cash 0%:** A our system (10 stocks); B A + idle cash in GOLDBEES; C A + empty slots filled
with earnings gap-ups (canslim/gapfill.py rules unchanged); D both. No tuning.
**Pass for D (against A):** more a year in each of 2016-19, 2020-22 and 2023-26; worst fall no more than 3 points deeper; still ahead of A with
double costs on everything, with gold cut to 8% a year, with gap-ups bought a day late, and without its 5 best trades' stocks; and gap-ups beat
at least 18 of 20 runs with random liquid stocks bought on the same days.
**Weakness, stated first:** these years were used many times for these rules, gold is a known winner of them, delisted stocks are missing, and
2006-15 can't be checked (no earnings data). A pass means "worth running on paper", not proven. Tax is shown as an estimate (20% on yearly gains).

## Addendum (2026-12-23, before it was run): gap-ups keep their slot
User: why sell a gap-up when its 8% stop has not been hit? **Version K:** D, but a gap-up is sold only by its own rules (8% stop, 25% below its
high); a new CAN SLIM stock waits for a free slot. **K replaces D if** it makes more a year in at least 2 of the 3 periods and overall, its worst fall is
no more than 3 points deeper, and it is still ahead of D at double costs and without the 5 best stocks of each. Otherwise D stays.

## Addendum 2 (2026-12-23, before it was run): buy the CAN SLIM stock AND keep the gap-up
User: "the canslim gets bought anyway". **Version M:** CAN SLIM stocks have their own 10 slots whatever gap-ups are held; a gap-up is bought only while
fewer than 10 stocks are held in all, and is sold only by its own rules. If the cash (and gold) runs out, new money is put in; a new stock gets
the size of an average holding. Returns are time-weighted, so added money is not profit. Same bar as version K, against D.
