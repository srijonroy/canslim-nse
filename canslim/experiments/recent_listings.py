"""Recent listings: two calculation fixes for stocks with a short quarterly history (user, 2026-12-09).

Prompted by Aditya Infotech (CPPLUS, listed Jul 2025): RS 98, profit +201%, near its high, but kept off the list by
  * 3-year profit growth: computed from quarterly TTM profit, which needs 16 quarters. Screener has 10 for CPPLUS, so
    the value is blank and the rule fails, although annual results go back to 2019 (3-year growth ~50%/yr).
  * ROE: latest annual profit / year-end equity. A year with an IPO raise inflates year-end equity (CPPLUS 19.6%);
    on average equity (start + end of year / 2, as Screener) it is 25.4%.
Variants (the rules and thresholds are unchanged; only how two inputs are calculated):
  A  3-year growth falls back to annual profit (latest FY / FY three years earlier), known 60 days after FY end,
     only where the quarterly value is blank
  B  ROE on average equity (previous FY-end and this FY-end), known 60 days after FY end, as now
  A+B both
Daily build, live config (data/tune/final.json). Standard bar against the live system.
"""
import numpy as np
import pandas as pd

from canslim import tune
from canslim.exp import STANDARD, Ctx, Experiment, Variant, compare


def _annual(fund, dates, cols, kind):
    out = {}
    for sym, f in fund.items():
        a = f.get("a_np")
        if a is None or not len(a):
            continue
        a = a.dropna().sort_index()
        if kind == "cagr":
            a3 = a.shift(3)
            v = (((a / a3) ** (1 / 3) - 1) * 100).where((a > 0) & (a3 > 0))
        else:
            eq = f["equity"].dropna().sort_index()
            eq = eq[eq.index.isin(a.index)]
            avg = (eq + eq.shift(1)) / 2
            v = (a / avg.reindex(a.index)).where(avg.reindex(a.index) > 0) * 100
            v = v.fillna(a / eq.reindex(a.index) * 100)          # first year: no previous equity, as now
        v = v.dropna()
        if not len(v):
            continue
        v.index = v.index + pd.Timedelta(days=60)
        v = v[~v.index.duplicated(keep="last")]
        out[sym] = v.reindex(v.index.union(dates)).ffill().reindex(dates)
    return pd.DataFrame(out, index=dates).reindex(columns=cols)


def panels(ctx):
    if not hasattr(ctx, "_rl"):
        L = ctx.lab
        dates, cols = L.S["ttm_cagr3"].index, L.S["ttm_cagr3"].columns
        ctx._rl = {"cagr_a": _annual(L.fund, dates, cols, "cagr"), "roe_avg": _annual(L.fund, dates, cols, "roe")}
    return ctx._rl


def score(fix_cagr, fix_roe):
    def f(ctx):
        L, X = ctx.lab, panels(ctx)
        S = dict(L.S)
        if fix_cagr:
            S["ttm_cagr3"] = L.S["ttm_cagr3"].fillna(X["cagr_a"])
        if fix_roe:
            S["roe"] = X["roe_avg"].where(X["roe_avg"].notna(), L.S["roe"])
        sc = tune.book_score(S, L.U, L.has_f, ctx.rules)
        base = ctx.score
        a, b = tune.TUNE
        n0, n1 = base.loc[a:b].notna().sum(axis=1).median(), sc.loc[a:b].notna().sum(axis=1).median()
        added = (sc.notna() & base.isna()).loc[a:].sum().sum()
        dropped = (base.notna() & sc.isna()).loc[a:].sum().sum()
        print(f"  pool median 2016-22 {n0:.0f} -> {n1:.0f}; stock-days added {added}, dropped {dropped}", flush=True)
        return sc
    return f


VARIANTS = [Variant("live system"),
            Variant("A: 3-year growth from annual results when quarters are short", score=score(True, False)),
            Variant("B: ROE on average equity", score=score(False, True)),
            Variant("A+B", score=score(True, True))]

INNER = Experiment(slug="recent-listings", title="", question="", tags="", variants=VARIANTS, bar=STANDARD)


def run(ctx):
    return compare(Ctx(daily=True), INNER)


EXPERIMENT = Experiment(
    slug="recent-listings", title="Recent listings: 3-year growth from annual results, ROE on average equity",
    question="Aditya Infotech was kept off the list by a blank 3-year growth (too few quarters) and a 19.6% ROE "
             "inflated by its IPO money. Do the two calculation fixes improve the system?",
    tags="recent listings, IPO, ROE, 3-year growth, data", run=run,
    method=__doc__.split("Variants", 1)[1].strip())
