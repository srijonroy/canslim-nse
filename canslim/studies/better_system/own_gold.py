"""Our own picks with idle money in gold, and whose stocks did better. Plan: data/tune/better-system/PLAN8.md
usage: PYTHONPATH=. python canslim/studies/better_system/own_gold.py RULESDIR PANELDIR"""
import sys, os, sqlite3
import numpy as np, pandas as pd
SP, PD = sys.argv[1:3]
sys.argv = [sys.argv[0], SP]
src = open("canslim/studies/backtest_check/fixed.py", encoding="utf-8").read().split("\na=list(days)")[0]   # data and the two rule sets, as in the audit
exec(src)
lsrc = open(lab.__file__, encoding="utf-8").read()
assert lsrc.count("e.attrs['ex']=float(ex.mean());") == 1                                                      # keep the daily share in stocks
exec(compile(lsrc.replace("e.attrs['ex']=float(ex.mean());", "e.attrs['ex']=float(ex.mean()); G['exd']=ex;"), "lab", "exec"), lab.__dict__ | {"G": G}, L := {})
sim = eval("sim", L) if "sim" in L else None
sim.__globals__["G"] = G
sys.path.insert(0, "canslim/studies/other_system"); sys.argv = [sys.argv[0], PD, "none"]
import sims as X
from canslim.momgold import GOLD_FILE
from canslim.data import adjust
g0 = X.W["gold"][["ao", "ac"]].astype(float); g1 = adjust(pd.read_parquet(GOLD_FILE)); cut = g0.ac.last_valid_index(); k = g0.ac[cut] / g1.close[cut]
gold = pd.concat([g0[:cut], pd.DataFrame({"ao": g1.open * k, "ac": g1.close * k})[lambda d: d.index > cut]]).reindex(days)
both = pd.concat([g0.ac, g1.close * k], axis=1, sort=True).dropna().pct_change().iloc[1:]; print("gold: two sources differ by more than 0.5% on", int((both.iloc[:, 0] - both.iloc[:, 1]).abs().gt(.005).sum()), "of", len(both), "days; joined at", cut.date())
gc = gold.ac.ffill().bfill(); go_ = gold.ao.where(gold.ao > 0).fillna(gc.shift()).fillna(gc)
def use(c, o): G["fc"], G["ff"] = c.values, o.values
use(gc, go_); END = pd.Timestamp("2026-10-01"); FIX, APP = P["BOTH FIXED (unknown = fail)"], P["AS THE APP RUNS NOW"]
cg = lambda z: ((z.iloc[-1] / z.iloc[0]) ** (365.25 / (z.index[-1] - z.index[0]).days) - 1) * 100; dd = lambda z: (z / z.cummax() - 1).min() * 100
yrs = lambda e: (lambda y: (pd.concat([pd.Series([e.iloc[0]], index=[0]), y]).pct_change().dropna() * 100).round(0).astype(int).to_dict())(e.groupby(e.index.year).last())
def line(n, e): print(f"{n:46s} {cg(e[:END]):5.1f}% a year, worst {dd(e[:END]):6.1f} | 16-19 {cg(e[:'2019']):5.1f} 20-22 {cg(e['2020':'2022']):5.1f} 23+ {cg(e['2023':END]):5.1f}", flush=True)
M1 = X.monthly(X.mom(), X.M, X.Z); M4 = X.half_gold(M1); n5 = X.bench(X.M, X.Z)
for n, e in (("Nifty 500 + dividends", n5), ("20 momentum stocks", M1), ("momentum + gold", M4)): line(n, e)
E_, EX, TR = {}, {}, {}
for tag, m in (("as now", APP), ("bug fixed", FIX)):
    e, t = sim(S(m), log=True); EX[tag] = pd.Series(G["exd"], index=days); E_[tag] = e; TR[tag] = t; line(f"our picks, idle cash 0%, {tag}", e)
    f = sim(S(m), fund=True); E_[tag + " gold"] = f; line(f"OUR PICKS + IDLE GOLD, {tag}", f); print("   by year", yrs(f), "| in stocks %.0f%%" % (f.attrs["ex"] * 100))
print("   momentum + gold by year", yrs(M4))
print("\nATTACKS on our picks + idle gold, bug fixed (and as now)")
w8 = pd.Series(np.arange(len(days)), index=days) / 252; r_ = np.log(cg(gc[:END]) / 100 + 1) - np.log(1.08); c8, o8 = gc * np.exp(-r_ * w8), go_ * np.exp(-r_ * w8)
for tag, m in (("bug fixed", FIX), ("as now", APP)):
    by = {}
    for x in TR[tag]: by[x[0]] = by.get(x[0], 0) + np.log1p(max(x[3], -.99))
    best = sorted(by, key=by.get)[-5:]
    use(c8, o8); line(f"  gold at 8% a year, {tag}", sim(S(m), fund=True)); use(gc, go_)
    line(f"  double cost, {tag}", sim(S(m), fund=True, cost=.006)); line(f"  a day late, {tag}", sim(S(m), fund=True, lag=1))
    line(f"  without {[cols[j] for j in best]}", sim(S(m), fund=True, ban=best))
print("\nIS THE GOLD PART REAL? bug fixed")
use(gc, gc); line("  gold traded at the day's close, not the morning", sim(S(FIX), fund=True)); hi = pd.concat([go_, gc], axis=1).max(axis=1)
use(gc, go_ * 1.0); r0 = E_["bug fixed"].pct_change().fillna(0) + (1 - EX["bug fixed"].shift().fillna(0)) * gc.pct_change().fillna(0); line("  separate sum: stocks + idle share x gold", (1 + r0).cumprod())
kk = 248; a_, b_, c_ = (z.pct_change(kk).dropna() for z in (E_["bug fixed gold"][:END], M4[:END], n5[:END])); ix_ = a_.index.intersection(c_.index)
print("  any 1 year: behind the Nifty 500 in %.0f%%, worst %.0f%%; momentum + gold behind in %.0f%%" % ((a_[ix_] < c_[ix_]).mean() * 100, a_.min() * 100, (b_[ix_] < c_[ix_]).mean() * 100))
a3, c3 = E_["bug fixed gold"][:END].pct_change(744).dropna(), n5[:END].pct_change(744).dropna(); print("  any 3 years: behind in %.0f%%" % ((a3 < c3.reindex(a3.index)).mean() * 100))
print("\nWHOSE STOCKS: the stocks part only, same days (days with 20%+ in our stocks), average return x 252")
m1 = M1.pct_change(); nn = n5.pct_change()
for tag in ("as now", "bug fixed"):
    x = EX[tag].shift(); r = (E_[tag].pct_change() / x).where(x > .2); d = pd.concat([r, m1, nn], axis=1, keys=list("omn")).dropna()
    for nm, z in (("all", d), ("2016-19", d[:"2019"]), ("2020-22", d["2020":"2022"]), ("2023+", d["2023":])):
        q = d.o - d.m if nm == "all" else z.o - z.m; print(f"  {tag:10s} {nm:8s} {len(z):5d} days: ours {z.o.mean() * 252:5.1%}  momentum {z.m.mean() * 252:5.1%}  Nifty 500 {z.n.mean() * 252:5.1%} | ours - momentum t = {q.mean() / q.std() * len(q) ** .5:.1f}")
    allm = pd.concat([m1, nn], axis=1).dropna(); print(f"  {tag}: our system holds 20%+ in stocks on {(x > .2).mean():.0%} of days")
a0 = list(days).index(pd.Timestamp("2026-09-30"))
for tag, m in (("as now", APP), ("bug fixed", FIX)): z = sim(S(m), fund=True, a=a0); print(f"\nsince 30 Sep to {days[-1].date()}, our picks + idle gold, {tag}: {z.iloc[-1] / z.iloc[0] - 1:+.1%}", end="")
c = sqlite3.connect("file:data/canslim.db?mode=ro", uri=True); rd = lambda s: pd.read_sql(s, c, index_col="date", parse_dates=["date"])
mg = rd("select * from momgold_equity"); pe = rd("select * from paper_equity"); gr = g1.close.reindex(mg.index).pct_change()
pnl = mg.equity.diff() - mg.gold.shift() * gr; mr = pnl / mg.stocks.shift(); x = pe.invested.shift() / pe.equity.shift(); pr = (pe.equity.pct_change() / x).where(x > .2)
t = pd.concat([pr, mr, pe.nifty500.pct_change()], axis=1, keys=["ours", "momentum", "Nifty500"]).replace([np.inf, -np.inf], np.nan)
print("\nPAPER, stocks part only:"); z = t.dropna(); print("  days we held stocks", z.index[0].date(), "to", z.index[-1].date(), ((1 + z).prod() - 1).mul(100).round(1).to_dict()); print("  momentum stocks since the start %.1f%%" % (((1 + mr[2:].fillna(0)).prod() - 1) * 100))
print("our holdings:", c.execute("select symbol, entry_date, round(entry,1), status, round(ret*100,1) from paper_trades order by entry_date").fetchall())
