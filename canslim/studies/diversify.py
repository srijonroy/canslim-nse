"""Diversification study: Nifty 50, gold, US stocks (S&P 500 / Nasdaq-100) in rupees, Jan 2006 - Nov 2026.
Rules are textbook settings fixed in advance (no tuning). Monthly data.
Assumptions: dividends added at typical yields (Nifty 1.3%, S&P 1.8%, NDX 0.8% a year); fund fees deducted
(Nifty 0.1%, gold 0.5%, US 0.5% a year); 0.25% cost on every rupee traded; cash earns 6% a year."""
import numpy as np
import pandas as pd

SP = r"C:\Project\asd\data\tune\diversify"
Y = pd.read_parquet(SP + r"\yahoo_raw.parquet")
Y.index = pd.to_datetime(Y.index)


def clean(s):
    s = s.dropna()
    r = s.pct_change()
    bad = (r.abs() > 0.05) & (r.shift(-1).abs() > 0.05) & (np.sign(r) != np.sign(r.shift(-1)))   # spike + reversal
    return s[~bad]


inr = clean(Y["INR=X"])
# Nifty 50: NSE index file (2005 -> Oct 2026), then the Fyers index file for the last weeks
d = pd.read_parquet("C:/Project/asd/data/indices/NIFTY 50.parquet")
d = d[~d["bad_print"].fillna(False).astype(bool)]
n1 = d["close"].astype(float); n1.index = pd.to_datetime(n1.index)
n2 = pd.read_parquet("C:/Project/asd/data/prices/NSE_NIFTY50-INDEX.parquet")["close"].astype(float)
n2.index = pd.to_datetime(n2.index)
n2 = n2[n2.index > n1.index.max()] * (n1.iloc[-1] / n2.asof(n1.index.max()))
nifty = pd.concat([n1, n2]).sort_index()
nifty = nifty[~nifty.index.duplicated()]

lv = pd.DataFrame({
    "Nifty": nifty,
    "Gold": clean(Y["GC=F"]) * inr.reindex(Y.index).ffill(),
    "SP500": clean(Y["^GSPC"]) * inr.reindex(Y.index).ffill(),
    "NDX": clean(Y["^NDX"]) * inr.reindex(Y.index).ffill(),
}).sort_index().ffill()
# Indian gold: use GOLDBEES (NSE, split-proof daily returns) where it exists; world gold in rupees outside it
_gb = pd.read_parquet(SP + r"\assets_daily.parquet")["GOLDBEES"].loc["2007-01-02":"2026-10-01"].dropna()
_wr = lv["Gold"].pct_change()
_gr = _wr.copy()
_gr.loc[_gb.index.min():_gb.index.max()] = _gb.reindex(_gr.loc[_gb.index.min():_gb.index.max()].index).fillna(0)
lv["Gold"] = (1 + _gr.fillna(0)).cumprod() * lv["Gold"].dropna().iloc[0]
M = lv.resample("ME").last().loc["2004-01-31":"2026-11-30"]
R = M.pct_change()
yield_ = {"Nifty": 0.013 - 0.001, "Gold": -0.005, "SP500": 0.018 - 0.005, "NDX": 0.008 - 0.005}
for k, y in yield_.items():
    R[k] = R[k] + y / 12
CASH_M = 1.06 ** (1 / 12) - 1
COST = 0.0025
START = "2006-01-31"


def run(weight_fn, assets):
    """weight_fn(t, hist) -> dict of target weights at month-end t (rest in cash); applied over month t+1."""
    dates = R.loc[START:].index
    v, w_cur, vals, turn = 1.0, {}, [], []
    for i in range(len(dates) - 1):
        t, nxt = dates[i], dates[i + 1]
        tgt = weight_fn(t, assets)
        keys = set(tgt) | set(w_cur)
        traded = sum(abs(tgt.get(k, 0) - w_cur.get(k, 0)) for k in keys)
        v *= 1 - COST * traded
        turn.append(traded)
        g = sum(tgt[k] * (1 + R.at[nxt, k]) for k in tgt) + (1 - sum(tgt.values())) * (1 + CASH_M)
        # drift weights for next month's trade calculation
        w_cur = {k: tgt[k] * (1 + R.at[nxt, k]) / g for k in tgt}
        v *= g
        vals.append((nxt, v))
    return pd.Series(dict(vals)), float(np.sum(turn)) / (len(dates) / 12)


def yearly_rebal(weights):
    def f(t, assets):
        return weights          # monthly reset to the same weights ~ close enough; cost charged on drift
    return f


def annual_fixed(weights):
    state = {"w": None}

    def f(t, assets):
        if state["w"] is None or t.month == 12:
            state["w"] = dict(weights)
            return dict(weights)
        return None
    return f


def mom12(t, k):
    h = M[k].loc[:t]
    return h.iloc[-1] / h.iloc[-13] - 1 if len(h) >= 13 else np.nan


def above_sma10(t, k):
    h = M[k].loc[:t]
    return h.iloc[-1] > h.iloc[-10:].mean() if len(h) >= 10 else False


def vol12(t, k):
    return R[k].loc[:t].iloc[-12:].std()


def inv_vol(assets, trend=False):
    def f(t, _):
        iv = {k: 1 / vol12(t, k) for k in assets}
        s = sum(iv.values())
        w = {k: v / s for k, v in iv.items()}
        if trend:
            w = {k: x for k, x in w.items() if above_sma10(t, k)}
        return w
    return f


def trend_equal(assets):
    return lambda t, _: {k: 1 / len(assets) for k in assets if above_sma10(t, k)}


def dual_mom(assets, top=1):
    cash12 = 1.06 - 1

    def f(t, _):
        m = {k: mom12(t, k) for k in assets}
        best = sorted([k for k in assets if m[k] > cash12], key=lambda k: -m[k])[:top]
        return {k: 1 / top for k in best}
    return f


# annual rebalance needs drift handling: simplest exact way = rebalance only in January, else hold drifted weights
def run_annual(weights):
    dates = R.loc[START:].index
    v, h, vals, turn = 1.0, None, [], []
    for i in range(len(dates) - 1):
        t, nxt = dates[i], dates[i + 1]
        if h is None or t.month == 12:
            cur = {k: x / v for k, x in h.items()} if h else {}
            traded = sum(abs(weights.get(k, 0) - cur.get(k, 0)) for k in set(weights) | set(cur))
            v *= 1 - COST * traded
            turn.append(traded)
            h = {k: v * x for k, x in weights.items()}
        h = {k: x * (1 + R.at[nxt, k]) for k, x in h.items()}
        v = sum(h.values())
        vals.append((nxt, v))
    return pd.Series(dict(vals)), float(np.sum(turn)) / (len(dates) / 12)


def stats(e):
    e = pd.concat([pd.Series({pd.Timestamp(START): 1.0}), e])
    yrs = (e.index[-1] - e.index[0]).days / 365.25
    cagr = e.iloc[-1] ** (1 / yrs) - 1
    r = e.pct_change().dropna()
    vol = r.std() * np.sqrt(12)
    dd = (e / e.cummax() - 1).min()
    y = e.resample("YE").last().pct_change().dropna()
    roll3 = (e / e.shift(36)) ** (1 / 3) - 1
    return {"CAGR %": round(cagr * 100, 1), "vol %": round(vol * 100, 1), "Sharpe": round((cagr - 0.06) / vol, 2),
            "worst fall %": round(dd * 100, 1), "worst year %": round(y.min() * 100, 1),
            "losing years": int((y < 0).sum()), "worst 3y %/yr": round(roll3.min() * 100, 1)}


def strategies(US):
    A = ["Nifty", "Gold", US]
    return {
        "100% Nifty": lambda: run_annual({"Nifty": 1.0}),
        "100% Gold": lambda: run_annual({"Gold": 1.0}),
        f"100% {US}": lambda: run_annual({US: 1.0}),
        "1/3 each (yearly)": lambda: run_annual({k: 1 / 3 for k in A}),
        "60 Nifty/20 Gold/20 US (yearly)": lambda: run_annual({"Nifty": .6, "Gold": .2, US: .2}),
        "Equal risk (monthly)": lambda: run(inv_vol(A), A),
        "Trend filter, 1/3 each": lambda: run(trend_equal(A), A),
        "Equal risk + trend filter": lambda: run(inv_vol(A, trend=True), A),
        "Dual momentum, best 1": lambda: run(dual_mom(A, 1), A),
        "Dual momentum, best 2": lambda: run(dual_mom(A, 2), A),
    }


curves = {}
for US in ("SP500", "NDX"):
    print(f"\n==== Nifty + Gold + {US} (in rupees), {START[:7]} -> 2026-11 ====")
    rows = []
    for name, fn in strategies(US).items():
        if US == "NDX" and name in ("100% Nifty", "100% Gold"):
            continue
        e, to = fn()
        curves[(US, name)] = e
        rows.append({"strategy": name, **stats(e), "traded/yr": round(to, 1)})
    print(pd.DataFrame(rows).to_string(index=False))

# sub-periods for robustness
print("\n==== CAGR % by sub-period (S&P 500 as the US asset) ====")
per = {"2006-12": ("2006", "2012"), "2013-19": ("2013", "2019"), "2020-26": ("2020", "2026")}
rows = []
for (US, name), e in curves.items():
    if US != "SP500":
        continue
    r = {"strategy": name}
    for lab, (a, b) in per.items():
        x = e.loc[a:b]
        base = e.loc[:str(int(a) - 1)].iloc[-1] if len(e.loc[:str(int(a) - 1)]) else 1.0
        yrs = (x.index[-1] - (pd.Timestamp(f"{int(a)-1}-12-31") if len(e.loc[:str(int(a) - 1)]) else pd.Timestamp(START))).days / 365.25
        r[lab] = round(((x.iloc[-1] / base) ** (1 / yrs) - 1) * 100, 1)
        sub = pd.concat([pd.Series({x.index[0] - pd.offsets.MonthEnd(1): base}), x])
        r[lab + " fall"] = round((sub / sub.cummax() - 1).min() * 100)
    rows.append(r)
print(pd.DataFrame(rows).to_string(index=False))

# calendar years for the main candidates
print("\n==== Calendar years % (S&P 500 as the US asset) ====")
pick = ["100% Nifty", "60 Nifty/20 Gold/20 US (yearly)", "1/3 each (yearly)", "Equal risk + trend filter",
        "Dual momentum, best 2"]
Ytab = pd.DataFrame({p: pd.concat([pd.Series({pd.Timestamp(START): 1.0}), curves[("SP500", p)]])
                     .resample("YE").last().pct_change().dropna().mul(100).round(0) for p in pick})
Ytab.index = Ytab.index.year
print(Ytab.to_string())
pd.to_pickle(curves, SP + r"\div_curves_goldbees.pkl")
