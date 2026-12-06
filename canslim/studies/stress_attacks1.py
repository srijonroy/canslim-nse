"""Attack batch 1 on the live CAN SLIM backtest. Research only; changes nothing in the repo."""
import random
import sys
import time

import numpy as np
import pandas as pd

sys.path.insert(0, r"C:\Project\asd")
from canslim import portfolio as pf, tune
from canslim.exp import Ctx

t0 = time.time()
P = lambda *a: print(f"[{time.time()-t0:5.0f}s]", *a, flush=True)
ctx = Ctx()
lab = ctx.lab
P("cache dates", lab.S.index.min() if hasattr(lab.S, "index") else "?", "->",
  lab.P["close"].index.max())
FULL = ("2016-01-01", None)


def st(res):
    s = res.stats
    return f"CAGR {s['CAGR %']}%  DD {s['maxDD %']}%  Sharpe {s['Sharpe']}  invested {s.get('invested %')}%"


base_cfg = ctx.cfg()
score = ctx.score
for name, per in (("2016-22", tune.TUNE), ("2023+", tune.HOLD), ("2016-now", FULL)):
    P("BASE", name, st(lab.run(score, base_cfg, period=per)))

# A) idle cash earns nothing (paper portfolio assumption)
for name, per in (("2016-22", tune.TUNE), ("2023+", tune.HOLD)):
    P("A cash 0%", name, st(lab.run(score, ctx.cfg(cash_yield=0.0), period=per)))

# B) remove the best stocks
res = lab.run(score, base_cfg, period=FULL)
T = res.trades.copy()
T["pnl_log"] = np.log1p(T.ret)
by = T.groupby("sym").pnl_log.sum().sort_values(ascending=False)
P("trades", len(T), "stocks", T.sym.nunique(), "top 10 stocks by summed log-return:")
print(by.head(10).round(2).to_string(), flush=True)
for k in (1, 3, 5, 10):
    sc = score.copy()
    sc[[c for c in by.index[:k] if c in sc.columns]] = np.nan
    P(f"B minus top {k}", "2016-now", st(lab.run(sc, base_cfg, period=FULL)),
      "| 2016-22", lab.run(sc, base_cfg, period=tune.TUNE).stats["CAGR %"])

# C) start-date dispersion, end fixed at 2022-12-31 and at now
ends = []
for y in range(2016, 2023):
    for m in (1, 4, 7, 10):
        s0 = f"{y}-{m:02d}-01"
        r1 = lab.run(score, base_cfg, period=(s0, "2022-12-31")).stats["CAGR %"] if y < 2022 else np.nan
        r2 = lab.run(score, base_cfg, period=(s0, None)).stats["CAGR %"]
        ends.append((s0, r1, r2))
C = pd.DataFrame(ends, columns=["start", "to 2022", "to now"])
P("C start-date CAGR spread\n" + C.describe().round(1).to_string())
print(C.sort_values("to now").head(5).to_string(), flush=True)

# E) live window replay vs paper (+9.3% 30 Sep -> 4 Dec, cash 0%)
try:
    r = lab.run(score, ctx.cfg(cash_yield=0.0), period=("2026-09-30", None))
    P("E backtest over paper window: ", r.equity.index[0].date(), "->", r.equity.index[-1].date(),
      f"{r.equity.iloc[-1]/r.equity.iloc[0]-1:+.1%}", "trades:", len(r.trades))
except Exception as e:
    P("E failed", e)

# D) random joint nudges of every rule threshold (+-20%), 40 draws, 2016-22 and 2023+
R0 = ctx.rules
num = {k: v for k, v in R0.items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
random.seed(7)
out = []
for i in range(40):
    r = dict(R0)
    for k, v in num.items():
        f = random.uniform(0.8, 1.2)
        r[k] = min(v * f, 0.99) if k == "prox" else v * f
    sc = tune.book_score(lab.S, lab.U, lab.has_f, r)
    a = lab.run(sc, base_cfg, period=tune.TUNE).stats
    b = lab.run(sc, base_cfg, period=tune.HOLD).stats
    out.append({**{k: round(r[k], 2) for k in num}, "cagr22": a["CAGR %"], "sh22": a["Sharpe"],
                "cagr23": b["CAGR %"], "dd22": a["maxDD %"]})
    if i % 5 == 4:
        P(f"D nudges {i+1}/40 done")
D = pd.DataFrame(out)
D.to_csv(r"C:\Project\asd\data\tune\stress-audit\nudges.csv", index=False)
P("D nudged-threshold results\n" + D[["cagr22", "sh22", "dd22", "cagr23"]].describe().round(2).to_string())
P("done")
