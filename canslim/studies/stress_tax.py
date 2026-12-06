"""After-tax: system (STCG/LTCG on realised trades each FY, interest on idle cash at 30% slab) vs Nifty buy-and-hold
taxed once at the end (LTCG). Rates by FY: STCG 15% / LTCG 10% (exempt before FY18) until 23-Jul-2024, then 20% / 12.5%.
Simplification: tax is paid out of the portfolio at each FY end (31 Mar); losses offset gains in the same FY and carry
forward. Ignores the Rs 1-1.25 lakh LTCG exemption (tiny vs these amounts) and cess/surcharge."""
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, r"C:\Project\asd")
from canslim.exp import Ctx

ctx = Ctx()
lab = ctx.lab


def rates(d):
    d = pd.Timestamp(d)
    if d >= pd.Timestamp("2024-07-23"):
        return 0.20, 0.125
    return 0.15, (0.10 if d >= pd.Timestamp("2018-04-01") else 0.0)


def after_tax(a, b, cash_yield, slab=0.30):
    res = lab.run(ctx.score, ctx.cfg(cash_yield=cash_yield), period=(a, b))
    E, T = res.equity, res.trades.copy()
    T["entry_date"], T["exit_date"] = pd.to_datetime(T.entry_date), pd.to_datetime(T.exit_date)
    # rupee gain per trade relative to equity at entry (equal slots of 1/n of equity)
    n = ctx.cfg().n
    T["gain"] = [E.asof(e) / n * r for e, r in zip(T.entry_date, T.ret)]
    T["long"] = (T.exit_date - T.entry_date).dt.days > 365
    expo = res.exposure.reindex(E.index).fillna(0)
    daily_rf = (1 + cash_yield) ** (1 / 252) - 1
    interest = (E.shift().fillna(E.iloc[0]) * (1 - expo.shift().fillna(0)) * daily_rf)
    fy = lambda d: d.year + (1 if d.month >= 4 else 0)
    mult, carry, paid = 1.0, 0.0, 0.0
    out = E.copy()
    for y in sorted({fy(d) for d in E.index}):
        end = min(pd.Timestamp(f"{y}-03-31"), E.index[-1])
        t = T[T.exit_date.map(fy) == y]
        st, lt = rates(end)
        g_s, g_l = t.loc[~t.long, "gain"].sum(), t.loc[t.long, "gain"].sum()
        net_s = g_s + carry
        carry = min(net_s, 0.0)
        tax = max(net_s, 0) * st + max(g_l, 0) * lt
        tax += interest[[fy(d) == y for d in interest.index]].sum() * slab
        # pay at FY end: scale everything after by (1 - tax / equity at that date)
        eq_end = E.asof(end) * mult
        f = 1 - tax * mult / eq_end
        mult *= f
        out.loc[out.index > end] *= f
        paid += tax
    yrs = (E.index[-1] - E.index[0]).days / 365.25
    pre = (E.iloc[-1] / E.iloc[0]) ** (1 / yrs) - 1
    post = (out.iloc[-1] / out.iloc[0]) ** (1 / yrs) - 1
    return pre, post, len(T), T.long.mean()


def index_after_tax(name, a, b):
    s = ctx.index(name).loc[a:b]
    g = s.iloc[-1] / s.iloc[0]
    lt = rates(b)[1]
    net = 1 + (g - 1) * (1 - lt)
    yrs = (s.index[-1] - s.index[0]).days / 365.25
    return g ** (1 / yrs) - 1, net ** (1 / yrs) - 1


for a, b in (("2016-01-01", "2022-12-30"), ("2023-01-01", "2026-11-13"), ("2016-01-01", "2026-11-13")):
    print(f"== {a[:4]}..{b[:7]}")
    for cy in (0.06, 0.0):
        pre, post, nt, lg = after_tax(a, b, cy)
        print(f"  system cash {cy:.0%}: pre-tax {pre*100:.1f}%  after-tax {post*100:.1f}%  ({nt} trades, {lg:.0%} held >1y)")
    for n in ("NIFTY 50", "NIFTY 500", "NIFTY MIDCAP 150"):
        p, q = index_after_tax(n, a, b)
        print(f"  {n:16s} pre-tax {p*100:.1f}%  after-tax (sold at the end) {q*100:.1f}%")
