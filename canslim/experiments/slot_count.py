"""How many stocks to hold: 5 to 15 (user, 2026-12-07: "why 10, why not 7").

Same live rules; only the number of slots changes (each slot = 1/N of the portfolio). Shown as a curve to see
whether 10 sits on a plateau or on a lucky spike, not to pick the best number on the decision years.
"""
from canslim.exp import Experiment, Variant

EXPERIMENT = Experiment(
    slug="slot-count", title="How many stocks to hold: 5 to 15",
    question="Is 10 slots a good choice, or would 7 (or another number) be better?", tags="sizing",
    method="Live rules, 0.3% cost each side, next-open fills; each slot 1/N of the portfolio at the buy.",
    variants=[Variant("10 (current)")] + [Variant(f"{n} slots", cfg={"n": n}) for n in (5, 6, 7, 8, 9, 12, 15)])
