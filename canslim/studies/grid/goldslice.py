"""Is the fixed gold slice robust? Reset month, gold at 8% a year, double costs. After the fact, a description, not part of the choice.
usage: python -m canslim.studies.grid.goldslice WORKDIR          the checks above
       python -m canslim.studies.grid.goldslice WORKDIR live     the rule exactly as the paper portfolio runs it (canslim/goldslice.py)"""
import sys

import numpy as np
import pandas as pd

from canslim.studies.grid import engine as E
from canslim.studies.grid.sweep import stats


def mix(x, g, own, flag, cost=.003):
    a, b, out = own, 1 - own, np.ones(len(x))
    for i in range(1, len(x)):
        a, b = a * x[i] / x[i - 1], b * g[i] / g[i - 1]
        if flag[i]:
            s = a + b
            s -= cost * (abs(a - own * s) + abs(b - (1 - own) * s))
            a, b = own * s, (1 - own) * s
        out[i] = a + b
    return out


def live():
    from canslim.cashfund import Fund
    from canslim.goldslice import simulate
    idx, D = E.W["idx"], E.run()
    bars = pd.read_pickle(sys.argv[1] + "/ref/gg.pkl")["bars"]        # the live gold file starts in 2023; this one has the older closes too
    r = simulate(pd.Series(D, index=idx.strftime("%Y-%m-%d")), Fund(bars))
    v = pd.DataFrame(r["eq"])
    x = {"system alone": D, "80 / 20, live code": v.equity.values}
    T = pd.DataFrame({n: stats(np.asarray(q), idx) for n, q in x.items()}).T
    T.round(2).to_csv("data/tune/grid/gold_slice_live.csv")
    print(T.round(1).to_string()), print(pd.DataFrame(r["moves"]).round(2).to_string())
    f = v.equity / v.equity.cummax() - 1
    print("worst fall ends", v.date[f.idxmin()])
    print("gold share between resets:", f"{(v.gold / v.equity)[1:].min():.0%} to {(v.gold / v.equity).max():.0%}")


if __name__ == "__main__":
    E.init(sys.argv[1])
    if sys.argv[2:] == ["live"]:
        sys.exit(live())
    idx, g, g8 = E.W["idx"], np.array(E.W["fund"]["gold"][1]), np.array(E.W["fund"]["gold8"][1])
    D, D8, D2 = E.run(), E.run({"idle": "gold8"}), E.run(cost=.006, fund_cost=.002)
    rows = []
    new = np.r_[False, idx.month[1:] != idx.month[:-1]]
    for own in (1, .9, .8, .7):
        q = [stats(mix(D, g, own, new & (idx.month == m)), idx) for m in range(1, 13)]
        a, f = [s["all"] for s in q], [s["fall all"] for s in q]
        k = lambda s: f"{s['all']:.1f} / {s['fall all']:.1f}"
        jan = new & (idx.month == 1)
        rows.append({"own": own, "a year, 12 reset months": f"{min(a):.1f} to {max(a):.1f}", "worst fall": f"{min(f):.1f} to {max(f):.1f}", "reset monthly": k(stats(mix(D, g, own, new), idx)),
                     "gold 8% a year": k(stats(mix(D8, g8, own, jan), idx)), "double cost": k(stats(mix(D2, g, own, jan, .006), idx)), "never reset": k(stats(own * D + (1 - own) * g / g[0], idx))})
    print(pd.DataFrame(rows).to_string(index=False))
    dd = pd.Series(D, index=idx)
    f = dd / dd.cummax() - 1
    print("worst fall of D ends", f.idxmin().date(), "from", dd[:f.idxmin()].idxmax().date(), "| gold then", round((g[idx.get_loc(f.idxmin())] / g[idx.get_loc(dd[:f.idxmin()].idxmax())] - 1) * 100, 1), "%")
