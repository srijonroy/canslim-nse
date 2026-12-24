"""PLAN20 follow-up: "buy as today, sell only after a stock misses two or more rules on 3 scans running" (W4) in the live code with the new-money rule. Reads only.
usage: python -m canslim.studies.grid.sell_later WORKDIR save (data/history/misses_2026.parquet, once) | app | long own|gold today|later"""
import sqlite3
import sys

import numpy as np
import pandas as pd

from canslim import gapfill, newmix, thisyear
from canslim.cashfund import Fund
from canslim.studies.grid import engine as E
from canslim.studies.grid.one_miss import cg, ranked, setup

def play(keep, *a, **k):
    r = gapfill.simulate(*a, **k, may_hold=keep)
    return pd.DataFrame(r["eq"]).set_index("date"), pd.DataFrame(r["trades"]), r


dd = lambda u: ((u / u.cummax()).min() - 1) * 100

if __name__ == "__main__":
    b, P, miss = setup(sys.argv[1])
    idx, syms = E.W["idx"], E.W["syms"]
    key = [f"{d:%Y-%m-%d}" for d in idx]
    if sys.argv[2] == "save":
        from canslim.holdlonger import MISSES
        rows = [(key[i], syms[j]) for i in range(len(key)) if thisyear.START <= key[i] < thisyear.LIVE for j in np.flatnonzero(miss[i] == 1)]
        pd.DataFrame(rows, columns=["date", "symbol"]).to_parquet(MISSES, index=False)
        raise SystemExit(f"saved {len(rows)} rows, {len({r[0] for r in rows})} days")
    if sys.argv[2] == "app":
        c = sqlite3.connect("file:data/canslim.db?mode=ro", uri=True)
        dates, market, snaps = thisyear.inputs(c)
        passing = {d: list(snaps[d][snaps[d].n_fail == 0].sort_values("sys_rank").index) for d in dates}
        at = {d: i for i, d in enumerate(key)}
        early = [d for d in dates if d < thisyear.LIVE]
        lost = [d for d in early if d not in at]
        same = [(len(set(passing[d]) & g), len(set(passing[d]) - g), len(g - set(passing[d]))) for d in early if d in at for g in [{syms[j] for j in np.flatnonzero(miss[at[d]] == 0)}]]
        print("days before 30 Sep without a miss count:", lost, "| stock-days on both lists, only in the app, only in the test data:", np.sum(same, 0).tolist())
        keep = {d: {syms[j] for j in np.flatnonzero(miss[at[d]] <= 1)} | set(passing[d]) if d < thisyear.LIVE else set(snaps[d].index[snaps[d].n_fail <= 1]) for d in dates}
        # scans from LIVE on: does the stored count agree with the test data?
        late = [d for d in dates if d >= thisyear.LIVE and d in at]
        print("stock-days that may be held, 30 Sep on: both / only app / only test data", np.sum([(len(keep[d] & g), len(keep[d] - g), len(g - keep[d])) for d in late for g in [{syms[j] for j in np.flatnonzero(miss[at[d]] <= 1)}]], 0).tolist())
        ind = {(s, d): g for d, x in snaps.items() for s, g in x.industry.items()}
        G = pd.read_parquet(newmix.GAPS)
        rows = list(G[G.date < thisyear.LIVE].sort_values(["date", "rs", "symbol"], ascending=[True, False, True])[["date", "symbol", "industry"]].itertuples(index=False))
        rows += c.execute("SELECT date, symbol, industry FROM gap_signals WHERE date>=? AND found=date ORDER BY date, rs DESC, symbol", (thisyear.LIVE,)).fetchall()
        gaps, own = {}, {}
        for d, s, g in rows:
            gaps.setdefault(d, []).append(s)
            own[s] = g
        gold = Fund(newmix.gold_bars(pd.read_parquet(newmix.GOLD_FILE)))
        who = lambda s, d: ind.get((s, d)) or own.get(s)
        for name, g, f in (("our own system", {}, None), ("picks + gap-ups + gold", gaps, gold)):
            print(f"\n== {name}, app lists, 1 Jan to {dates[-1]}")
            for rule, k in (("today", None), ("sell later", keep)):
                q, t, r = play(k, passing, market, who, g, fund=f, top_from=thisyear.START)
                u = pd.concat([pd.Series([1.0], [thisyear.BASE]), q.unit])
                m = u.groupby(u.index.str[:7]).last().pct_change().dropna() * 100
                shut = t[t.status == "closed"]
                by = t.groupby("symbol").pnl.sum().sort_values(ascending=False)
                print(f"{rule:11} {(u.iloc[-1] - 1) * 100:+.1f}%, worst fall {dd(u):.1f} | put in Rs {q.added.iloc[-1] / 1e5:.1f} lakh, worth {q.equity.iloc[-1] / 1e5:.2f}, profit {(q.equity.iloc[-1] - q.added.iloc[-1]) / 1e5:.2f} lakh | buys {len(t)}, sold {len(shut)}, {np.mean(shut.ret > 0):.0%} of them at a profit, at the stop {np.mean(shut.why.str.contains('stop')):.0%} | held now {int(q.n_pos.iloc[-1])}")
                print("            by month", m.round(1).to_dict())
                print("            most", (by.head(4) / 1e5).round(2).to_dict(), "least", (by.tail(3) / 1e5).round(2).to_dict())
                no = {s for s in ("CUPID",)}
                q2, _, _ = play(k, {d: [s for s in x if s not in no] for d, x in passing.items()}, market, who, {d: [s for s in x if s not in no] for d, x in g.items()}, fund=f, top_from=thisyear.START)
                print(f"            without CUPID {(q2.unit.iloc[-1] - 1) * 100:+.1f}%, worst fall {dd(q2.unit):.1f}")
                print("            held now:", ", ".join(f"{h.symbol} {h.ret:+.0%}" for h in t[t.status == "open"].sort_values("ret", ascending=False).itertuples()), "| next open: buy", [s for s, _ in r["buy"]], "sell", list(r["sell"]))
    else:
        system, rule = sys.argv[3:5]
        O, C = E.W["O"], E.W["C"]
        at, last = {d: i for i, d in enumerate(key)}, len(key)

        def opens(s, prev):
            i = at[prev] + 1
            while i < last and O[i, s] != O[i, s]:
                i += 1
            return (idx[i], O[i, s]) if i < last else None
        full = dict(zip(key, ranked(miss == 0)))
        market = {d: "CONFIRMED_UPTREND" if u else "CORRECTION" for d, u in zip(key, E.W["mk"][1])}
        gaps = {key[i]: g for i, g in E.gaps("base", "rs").items() if i < last} if system == "gold" else {}
        F = np.load(E.W["dir"] / "F_gold.npy")
        bars = pd.DataFrame({"fill": F[0], "close": F[1]}, index=idx).dropna()
        keep = {d: set(np.flatnonzero(m).tolist()) for d, m in zip(key, miss <= 1)} if rule == "later" else None
        q, t, _ = play(keep, full, market, lambda s, d: E.W["ind"][s] if E.W["ind"][s] >= 0 else None, gaps, opens, lambda s, d: C[at[d], s], Fund(bars) if system == "gold" else None, top_from=key[0])
        u = q.unit.set_axis(idx)
        print(f"{system:5} {rule:6} {cg(u):5.1f} a year, worst fall {dd(u):.1f} | 16-22 {cg(u[:'2022']):.1f}, 23-26 {cg(u['2023':]):.1f} | up to the end of 2025 {cg(u[:"2025"]):.1f}, worst fall {dd(u[:"2025"]):.1f} | new money Rs {(q.added.iloc[-1] - 1e6) / 1e5:.1f} lakh | trades {len(t)} | by year {(pd.concat([pd.Series([1.0], [pd.Timestamp('2015-12-31')]), u.resample('YE').last()]).pct_change().dropna() * 100).round(0).astype(int).tolist()}")
