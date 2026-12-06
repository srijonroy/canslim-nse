"""Attack batch 2: fair threshold nudges, prox sweep, small/mid benchmarks, top-winner price + liquidity check."""
import random
import sys
import time

import numpy as np
import pandas as pd

sys.path.insert(0, r"C:\Project\asd")
from canslim import tune
from canslim.exp import Ctx

t0 = time.time()
P = lambda *a: print(f"[{time.time()-t0:5.0f}s]", *a, flush=True)
SP = r"C:\Project\asd\data\tune\stress-audit"
ctx = Ctx()
lab = ctx.lab
cfg = ctx.cfg()
R0 = ctx.rules
FULL = ("2016-01-01", None)

# 1) prox sweep alone
for p in (0.75, 0.80, 0.82, 0.85, 0.88, 0.90, 0.95):
    sc = tune.book_score(lab.S, lab.U, lab.has_f, {**R0, "prox": p})
    a, b = lab.run(sc, cfg, period=tune.TUNE).stats, lab.run(sc, cfg, period=tune.HOLD).stats
    P(f"prox {p:.2f}: 2016-22 {a['CAGR %']}% Sh {a['Sharpe']} | 2023+ {b['CAGR %']}% Sh {b['Sharpe']}")

# 2) fair joint nudges: distance-from-high and RS gap +-20%, others +-20%
random.seed(11)
out = []
for i in range(40):
    r = dict(R0)
    r["prox"] = 1 - (1 - R0["prox"]) * random.uniform(0.8, 1.2)
    r["rs"] = 100 - (100 - R0["rs"]) * random.uniform(0.8, 1.2)
    for k in ("np_yoy", "sales", "cagr3", "roe"):
        r[k] = R0[k] * random.uniform(0.8, 1.2)
    sc = tune.book_score(lab.S, lab.U, lab.has_f, r)
    a, b = lab.run(sc, cfg, period=tune.TUNE).stats, lab.run(sc, cfg, period=tune.HOLD).stats
    out.append({k: round(r[k], 3) for k in ("prox", "rs", "np_yoy", "sales", "cagr3", "roe")} |
               {"cagr22": a["CAGR %"], "sh22": a["Sharpe"], "dd22": a["maxDD %"], "cagr23": b["CAGR %"]})
D = pd.DataFrame(out)
D.to_csv(SP + r"\nudges_fair.csv", index=False)
P("fair nudges\n" + D[["cagr22", "sh22", "dd22", "cagr23"]].describe().round(2).to_string())
P("share of nudges with 2016-22 CAGR < 20%:", round((D.cagr22 < 20).mean(), 2), " < live 25.6:",
  round((D.cagr22 < 25.6).mean(), 2))
print(D.corr(numeric_only=True)["cagr22"].round(2).to_string(), flush=True)

# 3) small / mid benchmarks, both periods (price indices)
res = {per: lab.run(ctx.score, cfg, period=pp) for per, pp in (("2016-22", tune.TUNE), ("2023+", tune.HOLD))}
for name in ("NIFTY 50", "NIFTY 500", "NIFTY MIDCAP 150", "NIFTY SMALLCAP 250", "NIFTY MICROCAP 250",
             "NIFTY MIDSMALLCAP 400"):
    try:
        s = ctx.index(name)
    except Exception as e:
        P(name, "missing", e); continue
    row = []
    for per, r in res.items():
        e = r.equity
        x = s.reindex(e.index, method="ffill").dropna()
        yrs = (x.index[-1] - x.index[0]).days / 365.25
        dd = (x / x.cummax() - 1).min()
        row.append(f"{per}: {((x.iloc[-1]/x.iloc[0])**(1/yrs)-1)*100:5.1f}%/yr DD {dd*100:5.1f}%")
    P(f"{name:22s}", " | ".join(row))
for per, r in res.items():
    P(f"{'SYSTEM':22s} {per}: {r.stats['CAGR %']}%/yr DD {r.stats['maxDD %']}%")

# 4) top winners: price check vs NSE bhavcopy + liquidity at entry
full = lab.run(ctx.score, cfg, period=FULL)
T = full.trades.copy()
T["lr"] = np.log1p(T.ret)
top = T.groupby("sym").lr.sum().sort_values(ascending=False).head(10).index
bh = pd.read_parquet(r"C:\Project\asd\data\cache\bhav_eq.parquet", columns=["date", "sym", "close", "value"])
bh["sym"] = bh["sym"].astype(str)
C, V = lab.P["close"], lab.P["volume"]
turn_all = (C * V).rolling(50, min_periods=20).mean()
rows = []
for _, t in T[T.sym.isin(top)].sort_values("ret", ascending=False).iterrows():
    s, d0, d1 = t.sym, pd.Timestamp(t.entry_date), pd.Timestamp(t.exit_date)
    b = bh[(bh.sym == s) & (bh.date >= d0) & (bh.date <= d1)].set_index("date").close
    fy = C[s].loc[d0:d1]
    # compare growth of close over the holding using daily returns on common days (bhav unadjusted ->
    # flag any day where the two disagree by > 2%)
    j = pd.concat([fy.pct_change(), b.pct_change()], axis=1, keys=["fy", "bh"]).dropna()
    bad = j[(j.fy - j.bh).abs() > 0.02]
    g_fy = fy.iloc[-1] / fy.iloc[0] - 1 if len(fy) else np.nan
    g_bh_adj = np.exp(np.log1p(j.bh.where((j.fy - j.bh).abs() <= 0.02, j.fy)).sum()) - 1 if len(j) else np.nan
    tv = turn_all[s].loc[:d0].dropna()
    rows.append({"sym": s, "entry": d0.date(), "exit": d1.date(), "ret %": round(t.ret * 100),
                 "fyers close gain %": round(g_fy * 100), "days disagree >2%": len(bad),
                 "disagree dates": ", ".join(f"{x:%Y-%m-%d}({j.fy[x]*100:+.0f}/{j.bh[x]*100:+.0f})" for x in bad.index[:3]),
                 "50d turnover Rs cr": round(tv.iloc[-1] / 1e7, 1) if len(tv) else np.nan})
W = pd.DataFrame(rows)
W.to_csv(SP + r"\top_winners_check.csv", index=False)
P("top-10 stocks' trades: price check + liquidity\n" + W.to_string(index=False))
tv_entry = [turn_all[s].loc[:pd.Timestamp(d)].dropna().iloc[-1] / 1e7 for s, d in zip(T.sym, T.entry_date)
            if len(turn_all[s].loc[:pd.Timestamp(d)].dropna())]
P("median 50d turnover at entry, all trades: Rs", round(float(np.median(tv_entry)), 1), "cr")
P("done")
