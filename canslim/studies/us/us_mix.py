"""US pieces inside our portfolio, and checks that the US result is not a data fault (PLAN14). usage: python -m canslim.studies.us.us_mix WORKDIR check|mix"""
import pickle
import sys

import numpy as np
import pandas as pd

from canslim.studies.us.us_test import A, B, M, cagr, dd, momentum, nasdaq, row, rupees, run

W = sys.argv[1]
if sys.argv[2] == "check":
    D = pickle.load(open(f"{W}/us.pkl", "rb"))
    y = pd.read_parquet("data/cache/etf_daily.parquet")
    e = momentum(D, 500, 500, rule=False, cost=0)
    s = pd.concat([e, y.SPY, y.IWM], axis=1, keys=["ours", "SPY", "IWM"]).dropna()
    print("500 most traded US stocks held equally, dollars: ours", round(cagr(s.ours), 1), "| S&P 500 fund", round(cagr(s.SPY), 1), "| small companies fund", round(cagr(s.IWM), 1), "| monthly moves agree with S&P", round(s.resample("ME").last().pct_change().corr().iloc[0, 1], 3))
    import yfinance as yf
    f = yf.download(["MTUM", "SPMO", "RSP"], start="2016-12-30", end="2026-12-11", progress=False, auto_adjust=True)["Close"]
    print("real US funds a year in dollars:", {k: round(cagr(f[k].dropna()), 1) for k in f}, "| our 40 strongest, no market rule:", round(cagr(momentum(D, 40, rule=False)), 1))
    bk = []
    u1 = run(D, gold=False, gaps=False, start=A, end=B, cost=.0015, book=bk)
    t = pd.DataFrame([(D["syms"][s], str(D["days"][i].date()), str(D["days"][o].date()) if o else "open", round(x / e_ * 100 - 100, 1), why) for s, g, i, o, e_, x, pd_, got, why in bk], columns=["s", "bought", "sold", "gain", "why"])
    print("U1 in dollars", round(cagr(u1), 1), "trades", len(t), "at a profit", f"{(t.gain > 0).mean():.0%}", "average win", round(t.gain[t.gain > 0].mean(), 1), "average loss", round(t.gain[t.gain <= 0].mean(), 1), "stopped out", f"{(t.why == 'stop').mean():.0%}")
    print("worst", t.sort_values("gain").head(14).values.tolist())
    print("best", t.sort_values("gain").tail(8).values.tolist())
    rng = np.random.default_rng(5)
    R = [cagr(momentum(D, 20, rule=False, pick=lambda j, k: rng.choice(np.flatnonzero(D["liq"][j]), k, replace=False))) for _ in range(40)]
    print("20 random US stocks a month, 40 tries, dollars a year: middle", round(np.median(R), 1), "range", np.percentile(R, [5, 95]).round(1))
else:
    S = pickle.load(open(f"{W}/us_series.pkl", "rb"))
    X = M.setup(f"{W}/live7.pkl", f"{W}/parts7.npz", f"{W}/mkt")
    X["idx"] = X["idx"][(X["idx"] >= A) & (X["idx"] <= B)]
    r = lambda e: e.reindex(X["idx"]).ffill().pct_change().fillna(0)
    d, cash, au, bt = X["core"], pd.Series(.05 / 250, X["idx"]), M.gold({**X, "idx": X["idx"]}), M.bitcoin(X)
    full = lambda k, us: M.mix(X, [(.7 * (1 - k), d), (.2 * (1 - k), bt), (.1, cash)] + ([(k * .9, us)] if k else []), [(.5, au)], cost=.01 if k else .003)
    J = {"D alone": M.mix(X, [(1, d)]), "the new mix X": full(0, None)}
    for n, s in (("Nasdaq fund", "U4 Nasdaq-100 fund held"), ("2x Nasdaq 200-day", "U5 2x Nasdaq, above 200-day"), ("20 strongest US, no rule", "U3 20 strongest, no market rule"), ("our rules on US stocks", "U1 our rules, US stocks")):
        for k in (.15, .3):
            J[f"D + {k:.0%} {n}"] = M.mix(X, [(1 - k, d), (k, r(S[s]))], cost=.01)
        J[f"X + 30% {n}"] = full(.3, r(S[s]))
    T = pd.DataFrame({k: row(v) for k, v in J.items()}).T
    T["worst 17-22"], T["worst 23-26"] = [dd(v[:"2022"]) for v in J.values()], [dd(v["2023":]) for v in J.values()]
    print(T.to_string(float_format=lambda v: f"{v:.1f}"))
    import less_traded as L
    print("\nIndia, same dates: with earnings checks, no gold")
    for n, g in (("our system", False), ("+ gap-ups", True)):
        z = row(run(X["D"], gold=False, gaps=g, start=A, end=B, shut_buy=L.G["up"], shut_sell=L.G["down"]))
        print("  ", n, {k: round(v, 1) for k, v in z.items()})
