"""Backtest of the paper portfolio's own code: the old 10-slot rule against holding everything on the list (2026-12-22).
Return and worst fall are on `unit` (time-weighted), so added money is not counted as profit. No cash interest.
usage: python -m canslim.studies.follow_list.test"""
import pandas as pd

from canslim import paper
from canslim.exp import Ctx
from canslim.experiments.exact_list import fills, lists_of
from canslim.reconcile import ranks


def main():
    ctx = Ctx(daily=True)
    lab, sc = ctx.lab, ctx.score.loc["2016-01-01":]
    ms = {f"{d:%Y-%m-%d}": s for d, s in lab.ms.items()}
    px, L = fills(lab.P), lists_of(sc, lab.ind)
    snaps = {d: ranks(sc.loc[d], lab.ind) for d in L}
    cg = lambda z: ((z.iloc[-1] / z.iloc[0]) ** (365.25 / (z.index[-1] - z.index[0]).days) - 1) * 100
    for name, kw in (("old: 10 slots", dict(follow_from=None)), ("new: whole list, uptrend only", dict(follow_from="2016-01-01")),
                     ("whole list, corrections too", dict(follow_from="2016-01-01", gate=False))):
        r = paper.simulate(list(L), ms, snaps.get, L, *px, **kw)
        E = pd.DataFrame(r["eq"]).set_index("date")
        E.index = pd.to_datetime(E.index)
        u = E.unit
        print(f"{name:30s} {cg(u):5.1f}% a year | 16-19 {cg(u[:'2019']):5.1f} 20-22 {cg(u['2020':'2022']):5.1f} 23+ {cg(u['2023':]):5.1f} "
              f"2026 {(u.iloc[-1] / u[:'2025'].iloc[-1] - 1) * 100:5.1f} | worst fall {(u / u.cummax() - 1).min() * 100:5.1f} | held avg "
              f"{E.n_pos.mean():.1f} max {E.n_pos.max()} | days over 10: {(E.n_pos > 10).mean():.0%} | trades a year {len(r['trades']) / 10.96:.0f}", flush=True)


if __name__ == "__main__":
    main()
