"""CAN SLIM mixed with gold / S&P 500, rebalanced every January, monthly, Jan 2016 - Oct 2026 (2026-12-05).
CAN SLIM = the backtest equity curve in data/tune/frameworks/equity.csv (live rules, idle cash at 6%, before tax).
Gold / S&P 500 / Nifty = the rupee curves from diversify.py (GOLDBEES spliced in, yields and fees included).
Run diversify.py first."""
import pandas as pd

SP = r"C:\Project\asd\data\tune\diversify"
cs = pd.read_csv(r"C:\Project\asd\data\tune\frameworks\equity.csv", index_col=0, parse_dates=True)["CAN SLIM (current)"].dropna()
c = pd.read_pickle(SP + r"\div_curves_goldbees.pkl")
g, us, n = c[("SP500", "100% Gold")], c[("SP500", "100% SP500")], c[("SP500", "100% Nifty")]
M = pd.DataFrame({"CANSLIM": cs.resample("ME").last(), "Gold": g, "SP500": us, "Nifty": n}) \
    .loc["2015-12-31":"2026-10-31"].pct_change().dropna()
print("monthly correlation with CAN SLIM:", M.corr()["CANSLIM"].round(2).drop("CANSLIM").to_dict())


def mix(w):
    v, h, vals = 1.0, None, []
    for t, r in M.iterrows():
        if h is None or t.month == 1:
            h = {k: v * x for k, x in w.items()}
        h = {k: x * (1 + r[k]) for k, x in h.items()}
        v = sum(h.values())
        vals.append(v)
    e = pd.Series(vals, index=M.index)
    yrs = len(e) / 12
    y = pd.concat([pd.Series({pd.Timestamp("2015-12-31"): 1.0}), e]).resample("YE").last().pct_change().dropna()
    return e, (e.iloc[-1] ** (1 / yrs) - 1) * 100, (e / e.cummax() - 1).min() * 100, y


rows, Y = [], {}
for lab, w in (("100% CAN SLIM", {"CANSLIM": 1}), ("70 CAN SLIM / 30 Gold", {"CANSLIM": .7, "Gold": .3}),
               ("60 CAN SLIM / 20 Gold / 20 S&P", {"CANSLIM": .6, "Gold": .2, "SP500": .2}),
               ("1/3 Nifty/Gold/S&P", {"Nifty": 1 / 3, "Gold": 1 / 3, "SP500": 1 / 3}), ("100% Nifty", {"Nifty": 1})):
    e, cg, dd, y = mix(w)
    Y[lab] = (y * 100).round(0)
    rows.append((lab, round(cg, 1), round(dd, 1), round(y.min() * 100, 1), int((y < 0).sum())))
R = pd.DataFrame(rows, columns=["mix", "CAGR %", "worst fall %", "worst year %", "losing yrs"])
print(R.to_string(index=False))
Y = pd.DataFrame(Y)
Y.index = Y.index.year
print(Y.to_string())
R.to_csv(SP + r"\canslim_blend.csv", index=False)
Y.to_csv(SP + r"\canslim_blend_years.csv")
