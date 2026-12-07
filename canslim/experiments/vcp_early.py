"""Does CAN SLIM buy its stocks late, after a contraction breakout? Can it buy at that breakout instead? (user, 2026-11-17)

User's observation: the stocks the system picks went through months of volatility contraction first, and the
system buys only after the price has already moved a lot (it needs RS >= 80 and price within 15% of the high).

Part A - measure it. Every trade of the live system (2016-22 and 2023+): was there a VCP breakout (experiments/vcp.py
definition: stage 2, three shrinking 20-session ranges ending <= 10%, first close above the 20-session high) in the
120 sessions before the buy? How far above that breakout's close did the system pay? Did those trades do better?

Part B - buy at the breakout. The earnings rules stay (profit +25%, sales +20% or 2 rising quarters, 3-year growth
15%, ROE 20%, margin up); the price rules are relaxed, and a NEW buy is allowed only within 5 sessions of a VCP
breakout. Holdings are kept while they pass the relaxed rules and rank in the top 30, as live.
  B1  earnings rules + uptrend, RS >= 60, no "within 15% of high" rule, buy only at a VCP breakout
  B2  earnings rules + uptrend, no RS rule, no high rule, buy only at a VCP breakout
  B3  live system, PLUS early buys from B1 (either the live rules pass, or B1 + a VCP breakout)
Decision bar (fixed before running): the standard harness bar against the live system (Sharpe +0.03 in both halves
of 2016-22, worst drop no more than 3 points deeper, large-cap Sharpe not lower). Note: every year 2016-26 has been
seen before, so even a pass would need the live record to confirm it.
"""
import numpy as np
import pandas as pd

from canslim import tune
from canslim.exp import STANDARD, TUNE_OUT, Experiment, Outcome, md_table, measure, Variant
from canslim.experiments import vcp


def _x(ctx):
    if not hasattr(ctx, "_vcpx"):
        X = vcp.panels(ctx.lab)
        ev = X["stage2"] & X["brk"] & X["vcp"]
        ctx._vcpx = {"ev": ev, "recent": ev.rolling(5, min_periods=1).max().fillna(0).astype(bool)}
    return ctx._vcpx


def relaxed(ctx, rs):
    r = {**ctx.rules, "rs": rs, "prox": None}
    return tune.book_score(ctx.lab.S, ctx.lab.U, ctx.lab.has_f, r)


def b3_score(ctx):
    live, rel = ctx.score, relaxed(ctx, 60)
    return rel.where(live.notna() | rel.notna())


def b3_entry(ctx):
    return ctx.score.notna() | _x(ctx)["recent"]


VARIANTS = [
    Variant("live system"),
    Variant("B1 earnings + uptrend, RS>=60, buy at VCP breakout", score=lambda c: relaxed(c, 60),
            sim=lambda c: {"entry_ok": _x(c)["recent"]}),
    Variant("B2 earnings + uptrend, no RS rule, buy at VCP breakout", score=lambda c: relaxed(c, None),
            sim=lambda c: {"entry_ok": _x(c)["recent"]}),
    Variant("B3 live + early buys at VCP breakouts", score=b3_score, sim=lambda c: {"entry_ok": b3_entry(c)}),
]


def part_a(ctx):
    lab = ctx.lab
    ev = _x(ctx)["ev"]
    C = lab.P["close"]
    days = C.index
    rows = []
    for pname, period in (("2016-22", tune.TUNE), ("2023+", tune.HOLD)):
        T = ctx.run(period=period).trades.copy()
        for t in T.itertuples():
            k = days.get_loc(pd.Timestamp(t.entry_date))
            j = C.columns.get_loc(t.symbol) if hasattr(t, "symbol") else C.columns.get_loc(t.sym)
            past = ev.iloc[max(0, k - 121):k - 1, j]
            hit = np.flatnonzero(past.values)
            r = {"period": pname, "ret": t.ret, "vcp_before": bool(len(hit))}
            if len(hit):
                kb = max(0, k - 121) + hit[-1]
                r["days since breakout"] = k - kb
                r["paid above breakout %"] = (t.entry / C.iat[kb, j] - 1) * 100
            rows.append(r)
    A = pd.DataFrame(rows)
    out = []
    for pname, g in A.groupby("period"):
        w, wo = g[g.vcp_before], g[~g.vcp_before]
        out.append({"period": pname, "trades": len(g), "with a VCP breakout in the 120 sessions before %":
                    round(len(w) / len(g) * 100, 1),
                    "median sessions from breakout to buy": w["days since breakout"].median(),
                    "median paid above the breakout close %": round(w["paid above breakout %"].median(), 1),
                    "avg return, trades after a VCP %": round(w.ret.mean() * 100, 1),
                    "avg return, other trades %": round(wo.ret.mean() * 100, 1),
                    "win %, after a VCP": round((w.ret > 0).mean() * 100, 0),
                    "win %, other": round((wo.ret > 0).mean() * 100, 0)})
        print("  " + "  ".join(f"{k}: {v}" for k, v in out[-1].items()), flush=True)
    return pd.DataFrame(out)


def run(ctx) -> Outcome:
    A = part_a(ctx)
    rows = []
    for v in VARIANTS:
        for r in measure(ctx, v):
            rows.append(r)
            print(f"  {r['period']:<8} {v.name:<56} CAGR {r['CAGR %']:>5}  Sharpe {r['Sharpe']:>5}  maxDD {r['maxDD %']:>6}"
                  f"  invested {r['invested %']}", flush=True)
    t = pd.DataFrame(rows)
    T = t[t.period == "2016-22"].set_index("variant")
    base = T.iloc[0]
    passed = [n for n in T.index[1:] if STANDARD.test(T.loc[n], base)]
    t["passes bar"] = [r.period == "2016-22" and r.variant in passed for r in t.itertuples()]
    out = TUNE_OUT / "vcp-early"
    out.mkdir(parents=True, exist_ok=True)
    A.to_csv(out / "late_entry.csv", index=False)
    a = A.set_index("period").loc["2016-22"]
    decision = (", ".join(passed) + " pass the bar") if passed else "no early-entry variant passes the bar"
    best = T.iloc[1:].sort_values("Sharpe", ascending=False).iloc[0]
    takeaway = (f"2016-22: {a['with a VCP breakout in the 120 sessions before %']}% of the system's buys came after a VCP "
                f"breakout, a median {a['median sessions from breakout to buy']:.0f} sessions later and "
                f"{a['median paid above the breakout close %']}% above the breakout price. Buying at the breakout instead: "
                f"best {best.name} {best['CAGR %']}%/yr, Sharpe {best['Sharpe']}, worst drop {best['maxDD %']}% vs live "
                f"{base['CAGR %']}% / {base['Sharpe']} / {base['maxDD %']}%. {decision}.")
    body = "**Part A - how late does the system buy?**\n\n" + md_table(A) + "\n\n**Part B - buying at the breakout**\n\n" + md_table(t)
    return Outcome(t, decision, takeaway, body, "Passed the bar - needs a decision" if passed else "Tested, not adopted",
                   tested=len(VARIANTS) - 1)


EXPERIMENT = Experiment(
    slug="vcp-early", title="Does CAN SLIM buy late, after a contraction breakout? Buying at the breakout instead",
    question="The system's picks often went through a volatility contraction and broke out before the system bought "
             "them, after a big move. How late is it, and does buying at the breakout (with the same earnings rules) "
             "do better?",
    tags="VCP, early entry, CAN SLIM, Minervini, breakout", bar=None, run=run,
    method=__doc__.split("Part A", 1)[1].split("Decision bar")[0].strip())
