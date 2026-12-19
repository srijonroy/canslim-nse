"""Trailing stop on the no-limit portfolio (user, 2026-12-19): sell when a stock closes x% below its highest close
since the buy. Run with the live portfolio's own simulate() (canslim/nolimit.py), which experiments/no_limit.py
showed to agree exactly with the backtest simulator.

Three ways of using it, at 8 to 30%:
  added     on top of the present exits (8% below the buy price, 3 failing scans)
  instead   replaces the 3-failing-scans exit: a stock that stops qualifying is kept until it falls (8% stop stays)
  winners   like "added", but the trailing stop starts only once the stock has been up 20%
Each with and without `wait_high`: after a trailing-stop sale the stock is bought again only above its old high.
Judge on 2016-22; 2023-now is the check.

usage: python -m canslim.experiments.trailing
"""
import pandas as pd

from canslim import nolimit
from canslim.exp import Ctx
from canslim.experiments.exact_list import PERIODS, fills, stat

LEVELS = (.08, .10, .12, .15, .20, .25, .30)
WAYS = {"added": {}, "instead": {"confirm": 0}, "winners": {"trail_after": .20}}


def main():
    ctx = Ctx(daily=True)
    sc = ctx.score.loc["2016-01-01":]
    passing = {f"{d:%Y-%m-%d}": list(v.dropna().sort_values(ascending=False).index) for d, v in sc.iterrows()}
    ms = {f"{d:%Y-%m-%d}": s for d, s in ctx.lab.ms.items()}
    px = fills(ctx.lab.P)
    variants = {"now (no trailing stop)": nolimit.Exits(), "instead, no trail (8% stop only)": nolimit.Exits(confirm=0)}
    for way, over in WAYS.items():
        for wait in (False, True):
            for x in LEVELS:
                variants[f"{way} {x:.0%}{', waits for new high' if wait else ''}"] = nolimit.Exits(trail=x, wait_high=wait, **over)
    rows = []
    for name, ex in variants.items():
        row = {"exit": name}
        for p in ("2016-22", "2023-now"):
            a, b = PERIODS[p]
            eq, tr, _, _ = nolimit.simulate({d: l for d, l in passing.items() if d >= a and (b is None or d <= b)}, ms, *px, ex=ex)
            e = pd.Series({pd.Timestamp(x["date"]): x["equity"] for x in eq})
            T = pd.DataFrame(tr)
            T = T[T.status == "closed"]
            s, y = stat(e), (e.index[-1] - e.index[0]).days / 365.25
            g = T.sort_values("entry_date").groupby("symbol")
            again = ((pd.to_datetime(T.entry_date) - pd.to_datetime(g.exit_date.shift())).dt.days <= 7).sum()
            row |= {f"{p} {k}": v for k, v in {"%/yr": s["a year %"], "Sharpe": s["Sharpe"], "DD": s["worst fall %"],
                    "sales/yr": len(T) / y, "avg win": T.ret[T.ret > 0].mean() * 100, "avg loss": T.ret[T.ret <= 0].mean() * 100,
                    "back in a week/yr": again / y, "held": pd.DataFrame(eq).n_pos.mean()}.items()}
        rows.append(row)
        print(f"{name:42}" + "  ".join(f"{k.split(' ', 1)[0][2:4]}:{k.split(' ', 1)[1]} {v:6.2f}" for k, v in row.items() if k != "exit"), flush=True)


if __name__ == "__main__":
    main()
