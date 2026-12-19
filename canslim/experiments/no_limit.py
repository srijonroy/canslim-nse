"""Backtest of the experimental paper portfolio (canslim/nolimit.py): hold every stock that qualifies.

all_qualifiers.py asked the same on 2026-12-07, before the 8% stop and with 6% a year on idle cash. This one uses the
live settings (stop on, cash earns nothing), adds "buy in any market", and checks that the live portfolio's own
simulate() gives the same result as the backtest simulator.

usage: python -m canslim.experiments.no_limit
"""
import pandas as pd

from canslim import nolimit, tune
from canslim.exp import Ctx
from canslim.experiments.exact_list import PERIODS, fills, stat

ALL = 10 ** 6
NOLIM = {"n": ALL, "keep_rank": ALL, "max_per_group": 0, "size_all": 10, "cash_yield": 0.0}
VARIANTS = {"main portfolio (max 10)": {"cash_yield": 0.0}, "no limit": NOLIM,
            "no limit, buys in any market": {**NOLIM, "market": "none"}}


def main():
    ctx = Ctx(daily=True)
    rows = []
    for p, (a, b) in PERIODS.items():
        for name, over in VARIANTS.items():
            r = ctx.run(cfg=ctx.cfg(**over), period=(a, b))
            y = (r.equity.index[-1] - r.equity.index[0]).days / 365.25
            rows.append({"period": p, "portfolio": name, **stat(r.equity), "sales a year": len(r.trades) / y,
                         "won %": (r.trades.ret > 0).mean() * 100, "invested %": r.exposure.mean() * 100})
            if p == "all" and name == "no limit":
                bt = r
    print(pd.DataFrame(rows).round(2).to_string(index=False))
    sc = ctx.score.loc["2016-01-01":]
    n = sc.notna().sum(axis=1)
    print(f"stocks passing a day: median {n.median():.0f}, over 10 on {(n > 10).mean():.0%} of days, most {n.max()}")
    passing = {f"{d:%Y-%m-%d}": list(v.dropna().sort_values(ascending=False).index) for d, v in sc.iterrows()}
    ms = {f"{d:%Y-%m-%d}": s for d, s in ctx.lab.ms.items()}
    eq, tr, _, _ = nolimit.simulate(passing, ms, *fills(ctx.lab.P))
    e = pd.Series({pd.Timestamp(x["date"]): x["equity"] for x in eq})
    b = bt.equity / bt.equity.iloc[0] * e.iloc[0]
    gap = (e / b.reindex(e.index) - 1).abs().max()
    print(f"live code against the backtest simulator: final {e.iloc[-1] / e.iloc[0]:.4f}x vs {b.iloc[-1] / b.iloc[0]:.4f}x, "
          f"largest gap on any day {gap:.3%}, sales {sum(t['status'] == 'closed' for t in tr)} vs {len(bt.trades)}; "
          f"most held {max(x['n_pos'] for x in eq)}, lowest cash {min(x['cash'] for x in eq):.0f}")


if __name__ == "__main__":
    main()
