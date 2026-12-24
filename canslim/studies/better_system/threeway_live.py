"""The live module (canslim/threeway.py) on the research data. usage: python threeway_live.py PANELDIR"""
import sys, os; sys.path.insert(0, os.getcwd()); sys.argv = [sys.argv[0], sys.argv[1], "none"]
from stack import *
from canslim import threeway as t, momgold as g
etf = pd.read_parquet("data/tune/diversify/assets_daily.parquet").NASDAQ100.reindex(days).fillna(0).values
for a, b, pk, cuts in ((M, Z, "live_2016_20.pkl", NEW), (A, M, "live_2006_20.pkl", OLD)):
    mg = pd.read_pickle(f"{sys.argv[1]}/{pk}"); p = days.searchsorted(mg.index); line("Nifty 500 + dividends", bench(a, b), cuts); line("momentum + gold, live code", mg, cuts)
    for n, r in (("index in rupees", US["^NDX"]),) + ((("the fund's own prices", etf),) if a == M else ()):
        c = pd.Series(np.cumprod(1 + r[p]), index=mg.index); line("three-way, live code, " + n, t.simulate(mg, pd.DataFrame({"open": c, "close": c}), g.signal_days(mg.index))["eq"].sum(axis=1), cuts)
