"""Does the backtest still behave exactly like the live system? (added 2026-12-08)

The weekly-checks shortcut (Sept - Dec 2026) and several data bugs were only found by replaying the backtest over the
live period and comparing. This does that every Saturday (run_daily.bat):
  1. rebuilds the daily backtest data (data/cache/build_daily.pkl) so it includes the latest prices and results
  2. for every stored live scan: the stocks passing all rules, live vs backtest
  3. the paper portfolio's trades and value vs a backtest replay from the first scan (no cash interest, as paper)
  4. data health, for bugs that would hit both alike: liquid stocks whose latest quarter is 200+ days old, or
     whose ROE is blank (both happened in Nov 2026)
Writes data/tune/reconcile/latest.json and appends data/tune/reconcile/history.csv. Any difference is a bug in one
of the two (or a data change since the scan) and must be explained before trusting either.

usage: python -m canslim.reconcile [--no-rebuild]
"""
import json
import sys
from pathlib import Path

import pandas as pd

from canslim import db, tune

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "tune" / "reconcile"


def ranks(row: pd.Series, ind: dict) -> pd.DataFrame:
    """One backtest day in the shape of the live snapshot, passing stocks only (any other stock counts as failing)."""
    s = row.dropna().sort_values(ascending=False, kind="stable")
    return pd.DataFrame({"sys_rank": range(1, len(s) + 1), "n_fail": 0, "industry": [ind.get(x) for x in s.index]}, index=s.index)


def run(rebuild: bool = True) -> dict:
    from canslim.exp import Ctx
    if rebuild:
        f = tune.CACHE / "build_daily.pkl"
        if f.exists():
            f.unlink()
    ctx = Ctx(daily=True)
    sc = ctx.score
    c = db.connect()
    live = pd.read_sql("SELECT date, symbol FROM snapshot WHERE n_fail = 0", c).groupby("date").symbol.apply(set)
    days = []
    for d, s in live.items():
        if pd.Timestamp(d) not in sc.index:
            days.append({"date": d, "issue": "no backtest data for this day"})
            continue
        b = set(sc.loc[d].dropna().index)
        if b != s:
            days.append({"date": d, "live_only": sorted(s - b), "backtest_only": sorted(b - s)})
    first, last = min(live.index), max(live.index)
    # replay with the paper portfolio's own simulate(), fed with the backtest's rankings, lists and prices
    from canslim import paper
    from canslim.experiments.exact_list import fills, lists_of
    sc = sc.loc[[pd.Timestamp(d) for d in sorted(live.index) if pd.Timestamp(d) in sc.index]]
    r = paper.simulate([f"{d:%Y-%m-%d}" for d in sc.index], dict(c.execute("SELECT date, state FROM market")),
                       lambda d: ranks(sc.loc[d], ctx.lab.ind), lists_of(sc, ctx.lab.ind), *fills(ctx.lab.P), top_from=paper.TOP_FROM)
    bt = {(t["symbol"], t["entry_date"]) for t in r["trades"] if t["status"] == "closed"}
    P = pd.read_sql("SELECT symbol, entry_date, status FROM paper_trades", c)
    pp_closed = {(s, e) for s, e, st in zip(P.symbol, P.entry_date, P.status) if st == "closed"}
    paper_eq = c.execute("SELECT equity FROM paper_equity ORDER BY date DESC LIMIT 1").fetchone()
    c.close()
    bt_eq = float(r["eq"][-1]["equity"])
    out = {"run": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"), "scans": len(live), "first": first, "last": last,
           "days_differing": days, "closed_trades_only_in_backtest": sorted(bt - pp_closed),
           "closed_trades_only_in_paper": sorted(pp_closed - bt), "backtest_value": round(bt_eq),
           "paper_value": round(paper_eq[0]) if paper_eq else None}
    # data health (bugs that hit live and backtest alike): liquid stocks with old results or a blank ROE
    from canslim import data
    F = data.fundamentals()
    snap = pd.read_sql("SELECT symbol, roe FROM snapshot WHERE date = ?", db.connect(), params=[last])
    cutoff = pd.Timestamp(last) - pd.Timedelta(days=200)
    old = sorted(s for s in snap.symbol if s in F and F[s]["q"].dropna().index.max() < cutoff)
    out["stale_results"] = old
    out["blank_roe"] = sorted(snap.symbol[snap.roe.isna()])
    out["ok"] = (not old and len(out["blank_roe"]) <= 5 and not days and not out["closed_trades_only_in_backtest"] and not out["closed_trades_only_in_paper"]
                 and paper_eq is not None and abs(bt_eq - paper_eq[0]) < 1000)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "latest.json").write_text(json.dumps(out, indent=1))
    h = OUT / "history.csv"
    row = pd.DataFrame([{"run": out["run"], "scans": out["scans"], "days_differing": len(days),
                         "trade_diffs": len(out["closed_trades_only_in_backtest"]) + len(out["closed_trades_only_in_paper"]),
                         "backtest_value": out["backtest_value"], "paper_value": out["paper_value"], "ok": out["ok"]}])
    row.to_csv(h, mode="a", header=not h.exists(), index=False)
    return out


if __name__ == "__main__":
    o = run(rebuild="--no-rebuild" not in sys.argv)
    match = not o["days_differing"] and not o["closed_trades_only_in_backtest"] and not o["closed_trades_only_in_paper"]
    print(("OK: backtest matches live, data healthy" if o["ok"] else
           ("DATA PROBLEM: backtest matches live, but some data is stale or blank" if match else
            "MISMATCH: backtest and live differ") + " - see data/tune/reconcile/latest.json")
          + f" ({o['scans']} scans, {len(o['days_differing'])} days differ, backtest Rs {o['backtest_value']:,} vs "
          f"paper Rs {o['paper_value']:,}; stale results {len(o['stale_results'])}, blank ROE {len(o['blank_roe'])})",
          flush=True)
