"""Test: skip a new buy when the stock gaps at the open (user's question 2026-12-01: "what if it gaps down 4%,
I am not going to buy, right?").

Today the system buys every signal at the next open, whatever the open is. Variants (fixed before running):
  base             buy at the open regardless (current)
  D2 / D3 / D4 / D5   skip the buy if the open is more than 2 / 3 / 4 / 5 % BELOW the signal-day close
  U5               skip if the open is more than 5 % ABOVE the signal-day close (book: don't chase > 5 % past the pivot)
  D4+U5            both: buy only if the open is between -4 % and +5 %
A skipped buy is dropped and the cash waits; the next evening's scan decides again (the stock is bought then if it
still ranks, at that next open).

Decision bar (fixed before running, same as voltest / holdtest), on 2016-22:
  adopt only if Sharpe >= base + 0.03 in BOTH halves, maxDD no worse than base by more than 3 points, and the
  large-cap-only Sharpe is not below base.  2023+ is shown as a check only.
Also, without changing the portfolio: the current system's trades split by the opening gap on the entry day, and
what the skipped stocks did next (60 trading days from the skipped open).

usage: python -m canslim.gaptest
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from canslim import portfolio as pf
from canslim import tune

OUT = Path(__file__).resolve().parent.parent / "data" / "tune" / "gaptest"
VARIANTS = {"base (buy at open)": (0, 0), "D2 skip gap-down > 2%": (0.02, 0), "D3 skip gap-down > 3%": (0.03, 0),
            "D4 skip gap-down > 4%": (0.04, 0), "D5 skip gap-down > 5%": (0.05, 0),
            "U5 skip gap-up > 5%": (0, 0.05), "D4+U5 buy only -4%..+5%": (0.04, 0.05)}
BUCKETS = [-1, -0.04, -0.02, 0, 0.02, 0.05, 10]
LABELS = ["< -4%", "-4 to -2%", "-2 to 0%", "0 to +2%", "+2 to +5%", "> +5%"]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    final = json.loads((OUT.parent / "final.json").read_text())
    print("loading data ...", flush=True)
    lab = tune.Lab()
    sc = tune.book_score(lab.S, lab.U, lab.has_f, final["rules"])
    O, C = lab.P["open"], lab.P["close"]
    fwd60 = C.shift(-60)
    rows, base = [], {}
    for period, (a, b) in {"2016-22": tune.TUNE, "2023+": tune.HOLD}.items():
        for name, (gd, gu) in VARIANTS.items():
            cfg = pf.Config(**{**final["cfg"], "gap_down": gd, "gap_up": gu})
            res, big = lab.run(sc, cfg, period=(a, b)), lab.run(sc.where(lab.big), cfg, period=(a, b))
            if gd == gu == 0:
                base[period] = res
            sk = res.gap_skips
            yrs = len(res.equity) / 252
            # what the skipped stocks did next: skipped open -> close 60 trading days later
            nxt = [fwd60.at[d, s] / (C.at[d, s] * (1 + g)) - 1 if pd.notna(fwd60.at[d, s]) else np.nan
                   for d, s, g in zip(sk.date, sk.sym, sk.gap)] if len(sk) else []
            row = {"period": period, "variant": name, **res.stats, "big Sharpe": big.stats["Sharpe"],
                   "skips/yr": round(len(sk) / yrs, 1),
                   "skipped: next 60d %": round(float(np.nanmean(nxt)) * 100, 1) if len(sk) else np.nan}
            if period == "2016-22":
                for h, (x, y) in tune.HALVES.items():
                    row[f"Sharpe {h}"] = pf.stats(res.equity.loc[x:y])["Sharpe"]
            rows.append(row)
            print(f"  {period:<8} {name:<26} CAGR {row['CAGR %']:>5}  Sharpe {row['Sharpe']:>5}  maxDD {row['maxDD %']:>6}"
                  + (f"  (16-19 {row['Sharpe 16-19']:>5} | 20-22 {row['Sharpe 20-22']:>5} | big {row['big Sharpe']:>5})"
                     if period == "2016-22" else f"  (big {row['big Sharpe']:>5})")
                  + f"  skips/yr {row['skips/yr']:>5}  skipped next60d {row['skipped: next 60d %']}%", flush=True)
    t = pd.DataFrame(rows)
    T = t[t.period == "2016-22"].set_index("variant")
    b0 = T.iloc[0]
    T["passes bar"] = [i > 0 and all(r[f"Sharpe {h}"] >= b0[f"Sharpe {h}"] + 0.03 for h in tune.HALVES)
                       and r["maxDD %"] >= b0["maxDD %"] - 3 and r["big Sharpe"] >= b0["big Sharpe"]
                       for i, (_, r) in enumerate(T.iterrows())]
    t.to_csv(OUT / "results.csv", index=False)

    # the current system's own trades by the opening gap on the entry day
    print("\ncurrent system's trades by opening gap on the entry day:")
    sp = []
    for period, res in base.items():
        tr = res.trades.copy()
        days = C.index
        prevc = [C.at[days[days.get_loc(pd.Timestamp(e)) - 1], s] for s, e in zip(tr.sym, tr.entry_date)]
        tr["gap"] = tr.entry.values / np.array(prevc) - 1
        tr["bucket"] = pd.cut(tr.gap, BUCKETS, labels=LABELS)
        for bk, g in tr.groupby("bucket", observed=False):
            sp.append({"period": period, "opening gap": bk, "trades": len(g),
                       "share %": round(len(g) / len(tr) * 100, 0),
                       "avg ret %": round(g.ret.mean() * 100, 1), "median ret %": round(g.ret.median() * 100, 1),
                       "win %": round((g.ret > 0).mean() * 100, 0)})
    sp = pd.DataFrame(sp)
    sp.to_csv(OUT / "trade_split.csv", index=False)
    print(sp.to_string(index=False))
    print("\n" + T[["CAGR %", "Sharpe", "Sharpe 16-19", "Sharpe 20-22", "big Sharpe", "maxDD %", "skips/yr",
                    "passes bar"]].to_string())
    win = T[T["passes bar"]]
    print("\nDECISION:", ", ".join(win.index) + " pass the bar" if len(win) else "no variant passes the bar")


if __name__ == "__main__":
    main()
