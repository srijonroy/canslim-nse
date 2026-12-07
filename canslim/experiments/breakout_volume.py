"""Consolidation breakout on big volume, with CAN SLIM (user, 2026-12-07/08). Daily build.

The same idea failed three times on the WEEKLY backtest (voltest.py, strict_book.py, vcp.py, 14-17 Nov), but a
breakout is a one-day event, so a weekly check mostly saw it days late. Here everything is daily.

Rules (vectorised, point-in-time):
  base      the L sessions before today: highest high = pivot, lowest low; depth = 1 - low / pivot <= D
  breakout  close above the pivot on volume >= K x the 50-day average volume (average up to yesterday)
  buy zone  a CAN SLIM stock (live rules) is bought only within W sessions after a breakout and while the close is
            no more than 5% above that pivot (O'Neil's buy range); everything else as live (daily, 10 stocks,
            sell after 3 failing scans, 8% stop, market filter)
Variants: flat base (L 25, D 15%), medium (L 35, D 25%), cup-like (L 60, D 35%); volume 1.5x (book: 40-50% above
average) and 2.5x ("huge"); plus "live OR breakout": normal live buys, and breakout stocks get priority.
"""
import numpy as np
import pandas as pd

from canslim.exp import Experiment, Variant

W = 5          # sessions a breakout stays buyable


def mask(lab, L: int, D: float, K: float) -> pd.DataFrame:
    P = lab.P
    h, lo, c, v = P["high"], P["low"], P["close"], P["volume"]
    pivot = h.rolling(L, min_periods=L).max().shift(1)
    depth = 1 - lo.rolling(L, min_periods=L).min().shift(1) / pivot
    avgv = v.rolling(50, min_periods=40).mean().shift(1)
    brk = (c > pivot) & (depth <= D) & (v >= K * avgv)
    pv = pivot.where(brk).ffill(limit=W - 1)                  # pivot of a breakout in the last W sessions
    ok = pv.notna() & (c <= 1.05 * pv)
    return ok.reindex(lab.S["rs_ibd"].index).fillna(False)


def entry(L, D, K):
    return lambda ctx: {"entry_ok": mask(ctx.lab, L, D, K)}


def prefer(L, D, K):
    """live buys, but breakout stocks rank first (score + 1000 on breakout days)."""
    def f(ctx):
        m = mask(ctx.lab, L, D, K).reindex_like(ctx.score).fillna(False)
        return ctx.score + np.where(m, 1000.0, 0.0)
    return f


SHAPES = {"flat base 5 wk, <=15% deep": (25, 0.15), "base 7 wk, <=25% deep": (35, 0.25),
          "cup-like 12 wk, <=35% deep": (60, 0.35)}
VARIANTS = [Variant("live (no breakout rule)")]
for name, (L, D) in SHAPES.items():
    for K in (1.5, 2.5):
        VARIANTS.append(Variant(f"only on breakout: {name}, vol {K}x", sim=entry(L, D, K)))
VARIANTS.append(Variant("live, breakouts first: base 7 wk, vol 1.5x", score=prefer(35, 0.25, 1.5)))
VARIANTS.append(Variant("live, breakouts first: base 7 wk, vol 2.5x", score=prefer(35, 0.25, 2.5)))

EXPERIMENT = Experiment(
    slug="breakout-volume", title="Buy CAN SLIM stocks on a consolidation breakout with big volume (daily)",
    question="Does waiting for a base breakout on heavy volume improve the live system now that the backtest is daily?",
    tags="entry, breakout, volume", variants=VARIANTS,
    method="Daily build; live rules, 10 stocks, sell after 3 failing scans, 8% stop, market filter, 0.3% cost each "
           "side. A breakout stays buyable for 5 sessions while the close is within 5% above the pivot.")
