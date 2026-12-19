"""Idle cash in NIFTYBEES instead of earning nothing (user, 2026-12-19), with the live portfolio's own simulate()
(canslim/cashfund.py). Checks first that simulate() without the fund equals the backtest simulator. Also writes the
starting holdings of the "already running" line (cashfund.SEED) from the same backtest.

usage: python -m canslim.experiments.cash_fund
"""
import json

import pandas as pd

from canslim import cashfund as cf
from canslim.exp import Ctx
from canslim.experiments.exact_list import PERIODS, fills, stat
from canslim.picktrack import index_px


def main():
    ctx = Ctx(daily=True)
    sc, P = ctx.score.loc["2016-01-01":], ctx.lab.P
    passing = {f"{d:%Y-%m-%d}": list(v.dropna().sort_values(ascending=False).index) for d, v in sc.iterrows()}
    ms = {f"{d:%Y-%m-%d}": s for d, s in ctx.lab.ms.items()}
    px, ind = fills(P), lambda s, d: ctx.lab.ind.get(s)
    etf, n50 = pd.read_parquet(cf.FUND_FILE), index_px("NIFTY50")
    fair = cf.fund_bars(etf, n50)
    raw = fair.assign(fill=cf.adjust(etf)["open"])
    funds = {"main (idle cash earns nothing)": None, "NIFTYBEES, fair morning price, 0.1%": cf.Fund(fair),
             "NIFTYBEES, fair morning price, 0.3%": cf.Fund(fair, 0.003), "NIFTYBEES, first print, 0.1%": cf.Fund(raw)}
    series = lambda r: pd.Series({pd.Timestamp(x["date"]): x["equity"] for x in r["eq"]})
    runs = {k: cf.simulate(passing, ms, ind, *px, fund=f) for k, f in funds.items()}
    curves = {k: series(r) for k, r in runs.items()}
    base = curves["main (idle cash earns nothing)"]
    bt = ctx.run(cfg=ctx.cfg(cash_yield=0.0), period=("2016-01-01", None)).equity
    print(f"check: largest gap to the backtest simulator {((base / base.iloc[0]) / (bt / bt.iloc[0]) - 1).abs().max():.2e}")
    for n in ("NIFTY50", "NIFTY500"):
        curves[n] = index_px(n).close.reindex(base.index).ffill().bfill()
    rows = []
    for k, e in curves.items():
        row = {"portfolio": k}
        for p, (a, b) in PERIODS.items():
            row.update({f"{p} {m}": v for m, v in stat(e.loc[a:b]).items()})
        row["behind Nifty 500, 1y %"] = (e.pct_change(248) < curves["NIFTY500"].pct_change(248))[248:].mean() * 100
        row["fund trades a year"] = len(runs[k]["moves"]) / (len(base) / 248) if k in runs else None
        rows.append(row)
    pd.set_option("display.width", 250, "display.max_columns", 30)
    print(pd.DataFrame(rows).round(2).set_index("portfolio").T.to_string())
    y = pd.DataFrame({k: e.groupby(e.index.year).last() for k, e in curves.items()})
    first = pd.DataFrame({k: [e.iloc[0]] for k, e in curves.items()}, index=[y.index[0] - 1])
    print((pd.concat([first, y]).pct_change().dropna() * 100).round(1).to_string())

    c = cf.db.connect()
    first_scan = c.execute("SELECT MIN(date) FROM snapshot").fetchone()[0]
    c.close()
    before = {d: s for d, s in passing.items() if d < first_scan}
    seed = cf.pack_seed(cf.simulate(before, ms, ind, *px)["state"], px[1])
    cf.SEED.write_text(json.dumps(seed, indent=1))
    print("already-running start:", seed["date"], list(seed["pos"]), "buy", seed["buy"], "sell", seed["sell"])


if __name__ == "__main__":
    main()
