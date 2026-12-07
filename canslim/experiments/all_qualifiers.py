"""Buy every stock that qualifies instead of at most 10 (user, 2026-12-07).

The live system holds at most 10 stocks, 10% each. The user asked why it is not "whatever qualifies". Same live
rules and ranking; only the number held and the slice size change (portfolio.Config.size_all / topup):
  * every qualifier, max 10% each: identical to today while 10 or fewer qualify; beyond that every new buy gets
    1/N of the portfolio and bigger holdings are trimmed at the open to pay for it
  * the same without the 3-per-industry limit (literally whatever qualifies)
  * every qualifier, fully invested: the money is always split equally across whatever qualifies (4 stocks ->
    25% each), holdings below 75% of their share topped up from spare cash at each rebalance
"""
from canslim.exp import Experiment, Variant

ALL = 10 ** 6
EXPERIMENT = Experiment(
    slug="all-qualifiers", title="Buy every stock that qualifies, not at most 10",
    question="Does holding every passing stock beat the 10-slot cap?", tags="sizing",
    method="Live rules and ranking, 0.3% cost each side, next-open fills. Trims to fund new buys also pay 0.3%. "
           "Idle cash earns 6% a year in the backtest, as in every other test.",
    variants=[Variant("current (max 10)"),
              Variant("every qualifier, max 10% each", cfg={"n": ALL, "size_all": 10}),
              Variant("every qualifier, max 10%, no industry limit", cfg={"n": ALL, "size_all": 10, "max_per_group": 0}),
              Variant("every qualifier, fully invested", cfg={"n": ALL, "size_all": 1, "topup": True})])
