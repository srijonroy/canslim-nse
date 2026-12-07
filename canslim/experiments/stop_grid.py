"""Stop-loss 7% to 20%, with 10 and with 7 stocks (user, 2026-12-07: "if 7-8% isn't working go till 15").

The book pairs a concentrated portfolio (6-7 stocks, p. 282) with a 7-8% stop. The live system has no stop and holds
up to 10. Stop on the close (sell at the next open when a close is that far below the buy price); everything else
live. A stopped stock can be bought again at a later rebalance if it still qualifies, as in every earlier stop test.
"""
from canslim.exp import Experiment, Variant

STOPS = (0.07, 0.08, 0.09, 0.10, 0.11, 0.12, 0.13, 0.15, 0.20)
EXPERIMENT = Experiment(
    slug="stop-grid", title="Stop-loss 7% to 20%, with 10 and with 7 stocks",
    question="Is there a stop-loss level that helps, alone or with a 7-stock portfolio?", tags="sell rules, sizing",
    method="Stop on the closing price, filled at the next open, 0.3% cost each side; all other rules live.",
    variants=[Variant("10 stocks, no stop (current)")]
    + [Variant(f"10 stocks, {s:.0%} stop", cfg={"stop": s}) for s in STOPS]
    + [Variant("7 stocks, no stop", cfg={"n": 7})]
    + [Variant(f"7 stocks, {s:.0%} stop", cfg={"n": 7, "stop": s}) for s in STOPS])
