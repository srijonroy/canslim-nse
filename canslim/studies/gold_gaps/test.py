"""Our picks + earnings gap-ups + gold, see data/tune/better-system/PLAN9.md.
usage: python -m canslim.studies.gold_gaps.test prepare WORKDIR ; python -m canslim.studies.gold_gaps.test run WORKDIR"""
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

A, Z = "2016-01-01", "2026-12-18"
G = {}


def prepare(w):
    from canslim import gapfill
    from canslim.data import ROOT
    from canslim.exp import Ctx
    from canslim.momgold import GOLD_FILE
    from canslim.pickgold import gold_bars
    ctx = Ctx(daily=True)
    lab, sc = ctx.lab, ctx.score.loc[A:Z]
    cols = np.array(sc.columns)
    passing = {f"{d:%Y-%m-%d}": [cols[j] for j in np.argsort(-np.nan_to_num(v, nan=-1), kind="stable")[:int(np.isfinite(v).sum())]]
               for d, v in zip(sc.index, sc.values)}
    gs = gapfill.signals(lab.P, lab.U, lab.S["rs_ibd"], {s: f["q"]["known"] for s, f in lab.fund.items() if "q" in f}, sc.index)
    gs = gs.sort_values(["date", "rs", "symbol"], ascending=[True, False, True])
    U = lab.U.reindex(sc.index)
    liquid = {d: list(U.columns[U.loc[d].fillna(False).astype(bool)]) for d in gs.date.unique()}
    old = (1 + pd.read_parquet(ROOT / "data/tune/diversify/assets_daily.parquet").GOLDBEES.fillna(0)).cumprod()   # daily changes
    new = gold_bars(pd.read_parquet(GOLD_FILE))
    cut = new.index[0]                                     # before 2023: closes only, so a trade gets that day's close
    old = old[old.index <= cut] * (new.close.iloc[0] / old[:cut].iloc[-1])
    bars = pd.concat([pd.DataFrame({"fill": old, "close": old})[:cut - pd.Timedelta(days=1)], new])[A[:4]:]
    print("gold", bars.index[0].date(), "biggest daily move", round(bars.close.pct_change().abs().max() * 100, 1), "| gap-ups", len(gs))
    pickle.dump(dict(passing=passing, ms={f"{d:%Y-%m-%d}": s for d, s in lab.ms.items()}, ind=lab.ind, bars=bars, liquid=liquid,
                     gaps=gs.groupby("date").symbol.apply(list).to_dict(), P={k: lab.P[k] for k in ("open", "close")}), open(Path(w) / "gg.pkl", "wb"))


def init(w):
    from canslim.experiments.exact_list import fills
    G.update(pickle.load(open(Path(w) / "gg.pkl", "rb")))
    G["px"] = fills(G["P"])


def week_days(ds, wd):
    """One scan a week: the last one up to weekday wd (0 = Monday), or the week's first scan if there is none."""
    x = pd.Series(ds, index=pd.to_datetime(ds))
    wk = x.index.to_period("W")
    ok = x[x.index.weekday <= wd]
    a = ok.groupby(ok.index.to_period("W")).last()
    first = x.groupby(wk).first()
    return set(a) | set(first[~first.index.isin(a.index)])


def weekly(w):
    """Sell checks once a week, PLAN10.md."""
    names, jobs = ["Mon", "Tue", "Wed", "Thu", "Fri"], []
    for p, g, au in (("A", 0, 0), ("D", 1, 1)):
        jobs.append((f"{p} daily (now)", g, au, {}))
        jobs.append((f"{p} daily (now), double cost", g, au, {"double": 1}))
        for v, o in (("W1", {}), ("W2", {"wstop": 1})):
            jobs += [(f"{p} {v} {n}", g, au, {**o, "day": i}) for i, n in enumerate(names)]
            jobs.append((f"{p} {v} Fri, double cost", g, au, {**o, "day": 4, "double": 1}))
    with ProcessPoolExecutor(6, initializer=init, initargs=(w,)) as ex:
        out = list(ex.map(one, jobs))
    R = pd.DataFrame({o[0]: {**stats(o[1]), "trades": o[3]} for o in out}).T
    for p in "AD":
        for v in ("W1", "W2"):
            R.loc[f"{p} {v} AVERAGE of 5 days"] = R.loc[[f"{p} {v} {n}" for n in names]].mean()
    pd.set_option("display.width", 200, "display.max_columns", 20)
    print(R.sort_index().round(2).to_string())
    R.to_csv("data/tune/better-system/weekly_sells.csv")


def one(job):
    from canslim import gapfill
    from canslim.cashfund import Fund
    name, gaps, gold, opt = job
    gapfill.COST = .006 if opt.get("double") else .003
    bars = G["bars"]
    if opt.get("gold8"):
        k = pd.Series(1.08 ** ((bars.index - bars.index[0]).days / 365.25), index=bars.index)
        bars = pd.DataFrame({"fill": k, "close": k})
    drop = set(opt.get("drop", ()))
    passing = {d: [s for s in x if s not in drop] for d, x in G["passing"].items()}
    g = {d: [s for s in x if s not in drop] for d, x in G["gaps"].items()} if gaps else {}
    if opt.get("late"):
        ds = list(passing)
        at = {d: i for i, d in enumerate(ds)}
        g = {ds[at[d] + 1]: x for d, x in g.items() if at[d] + 1 < len(ds)}
    if "seed" in opt:
        rng = np.random.default_rng(opt["seed"])
        g = {d: list(rng.choice(G["liquid"][d], len(x), replace=False)) for d, x in g.items()}
    r = gapfill.simulate(passing, G["ms"], lambda s, d: G["ind"].get(s), g, *G["px"],
                         fund=Fund(bars, .002 if opt.get("double") else .001) if gold else None,
                         give_way=not opt.get("keep"), add_money=bool(opt.get("money")),
                         sell_on=week_days(list(passing), opt["day"]) if "day" in opt else None, weekly_stop=bool(opt.get("wstop")))
    e = pd.Series({pd.Timestamp(x["date"]): x["unit"] for x in r["eq"]})      # = value / start unless money was added
    pnl = pd.DataFrame(r["trades"]).groupby("symbol").pnl.sum().sort_values(ascending=False)
    G["last"] = r
    return name, e, list(pnl.index[:5]), len(r["trades"])


def stats(e):
    cg = lambda z: ((z.iloc[-1] / z.iloc[0]) ** (365.25 / (z.index[-1] - z.index[0]).days) - 1) * 100
    y = e.groupby(e.index.year).last()
    y = pd.concat([pd.Series({y.index[0] - 1: e.iloc[0]}), y]).pct_change().dropna()
    bank, net = 0.0, 1.0
    for r in y:                                             # 20% on each year's gain, losses carried forward
        g = r + bank
        bank, tax = (g, 0) if g < 0 else (0.0, .2 * g)
        net *= 1 + r - tax
    return dict(all=cg(e), y1619=cg(e[:"2019"]), y2022=cg(e["2020":"2022"]), y23=cg(e["2023":]), worst=(e / e.cummax() - 1).min() * 100,
                y2026=(e.iloc[-1] / e[:"2025"].iloc[-1] - 1) * 100, sharpe=e.pct_change().mean() / e.pct_change().std() * 252 ** .5,
                after_tax=(net ** (1 / 10.96) - 1) * 100)


def keep(w):
    """Do gap-ups give their slot to CAN SLIM stocks (D) or keep it (K)?"""
    jobs = []
    for n, k in (("D gives its slot", {}), ("K keeps its slot", {"keep": 1}), ("M keeps it, money added", {"money": 1})):
        jobs += [(n, 1, 1, k), (n + ", double cost", 1, 1, {**k, "double": 1}), (n + ", a day late", 1, 1, {**k, "late": 1}),
                 (n + ", no gold", 1, 0, k)]
    with ProcessPoolExecutor(6, initializer=init, initargs=(w,)) as ex:
        out = list(ex.map(one, jobs))
        out += list(ex.map(one, [(o[0] + ", without its 5 best", 1, 1, {**j[3], "drop": o[2]}) for o, j in zip(out, jobs) if not {"double", "late"} & set(j[3]) and j[2]]))
    pd.set_option("display.width", 200, "display.max_columns", 20)
    R = pd.DataFrame({o[0]: {**stats(o[1]), "trades": o[3]} for o in out}).T.round(2)
    print(R.to_string())
    R.to_csv("data/tune/better-system/gold_gaps_keep.csv")
    init(w)
    one(("M", 1, 1, {"money": 1}))
    q = pd.DataFrame(G["last"]["eq"])
    print("M: stocks held, average", round(q.n_pos.mean(), 1), "most", q.n_pos.max(), "| over 10 on", f"{(q.n_pos > 10).mean():.0%} of days | money put in",
          round(q.added.iloc[-1] / 1e5, 1), "lakh, worth", round(q.equity.iloc[-1] / 1e5, 1), "lakh")
    one(("D", 1, 1, {}))
    T = pd.DataFrame(G["last"]["trades"])
    X = T[T.why == "gave its slot to a CAN SLIM stock"].copy()
    ix, C = G["P"]["close"].index, G["P"]["close"].ffill()
    for n in (21, 63, 126):
        X[f"next {n}"] = [C[s].iloc[min(ix.searchsorted(pd.Timestamp(d)) + n, len(ix) - 1)] / p - 1 for s, d, p in zip(X.symbol, X.exit_date, X.exit)]
    print(len(X), "gap-ups pushed out; return when sold: median", round(X.ret.median() * 100, 1), "| after that, median / mean %:",
          {n: (round(X[f"next {n}"].median() * 100, 1), round(X[f"next {n}"].mean() * 100, 1)) for n in (21, 63, 126)})


def main(w):
    base = [("A our system", 0, 0, {}), ("B + gold", 0, 1, {}), ("C + gap-ups", 1, 0, {}), ("D + both", 1, 1, {})]
    more = [("A double cost", 0, 0, {"double": 1}), ("D double cost", 1, 1, {"double": 1}), ("D gold only 8%", 1, 1, {"gold8": 1}),
            ("D gap-ups a day late", 1, 1, {"late": 1})] + [(f"random {i}", 1, 1, {"seed": i}) for i in range(20)]
    with ProcessPoolExecutor(6, initializer=init, initargs=(w,)) as ex:
        out = list(ex.map(one, base + more))
        top = next(o[2] for o in out if o[0] == "D + both")
        out.append(ex.submit(one, ("D without its 5 best", 1, 1, {"drop": top})).result())
    R = pd.DataFrame({o[0]: {**stats(o[1]), "trades": o[3]} for o in out}).T.round(2)
    pd.set_option("display.width", 200, "display.max_columns", 20)
    rnd = R.index.str.startswith("random")
    print(R[~rnd].to_string())
    print("5 best:", top, "| random stocks instead of gap-ups: median", R[rnd]["all"].median(), "best", R[rnd]["all"].max(), "| gap-ups beat",
          int((R[rnd]["all"] < R.at["D + both", "all"]).sum()), "of 20")
    R.to_csv("data/tune/better-system/gold_gaps.csv")


if __name__ == "__main__":
    {"prepare": prepare, "run": main, "keep": keep, "weekly": weekly}[sys.argv[1]](sys.argv[2])
