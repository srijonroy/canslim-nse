"""Fill holes in quarterly history (2026-12-21, user: "fill the data gaps").

Screener's consolidated figures often start late or skip years (CUPID: no consolidated results Mar 2022-Sep 2023),
while the standalone figures cover those quarters. For every company whose stored basis is consolidated and whose
quarterly history has holes, this fetches the standalone chart history into the json as "history_s";
data.fundamentals fills only the missing quarters from it.

usage: python -m canslim.fillgaps [SYMBOL ...]     (default: every consolidated company with holes)
"""
import json
import sys
import time

from canslim import fundamentals as fu


def holes(name: str) -> bool:
    import pandas as pd
    d = fu.load(name) or {}
    h = (d.get("history") or {}).get("Quarter Sales") or []
    if not h:
        return False
    idx = pd.DatetimeIndex([x[0] for x in h if x[1] is not None])
    full = pd.date_range(idx.min(), idx.max(), freq="QE")
    return len(full) > len(idx)


def main(names):
    from playwright.sync_api import sync_playwright
    t0 = time.time()
    with sync_playwright() as p:
        b = p.chromium.connect_over_cdp("http://127.0.0.1:9222")
        ctx = b.contexts[0]
        page = next((x for x in ctx.pages if "screener.in" in x.url), None) or ctx.new_page()
        if "screener.in" not in page.url:
            page.goto("https://www.screener.in/")
        done = 0
        for i, n in enumerate(names, 1):
            f = fu.path_for(n)
            d = json.loads(f.read_text())
            if "history_s" in d or not d.get("company_id"):
                continue
            try:
                d["history_s"] = fu.fetch_history(page, d["company_id"], consolidated=False)
            except Exception as e:
                print(f"[{i}/{len(names)}] {n}: {e}", flush=True)
                continue
            f.write_text(json.dumps(d))
            done += 1
            got = len((d["history_s"] or {}).get("Quarter Sales") or [])
            el = time.time() - t0
            print(f"[{i}/{len(names)}] {n:<14} standalone quarters {got:3d}  eta {el / done * (len(names) - i) / 60:.0f}m",
                  flush=True)


# ------------------------------------------------------------------ NSE result filings (XBRL)
def _xbrl_figures(xml: str, qe):
    """Quarter's revenue and net profit (Rs crore) from an NSE results XBRL file, or None."""
    import re
    import pandas as pd
    ctx = {}
    for tag in ("DateOfStartOfReportingPeriod", "DateOfEndOfReportingPeriod"):
        for c, v in re.findall(r'<[\w-]+:' + tag + r' contextRef="([^"]+)"[^>]*>([^<]+)<', xml):
            ctx.setdefault(c, {})[tag] = pd.Timestamp(v.strip())
    want = None
    for c, v in ctx.items():
        a, b = v.get("DateOfStartOfReportingPeriod"), v.get("DateOfEndOfReportingPeriod")
        if a is not None and b is not None and b == qe and 80 <= (b - a).days <= 100:
            want = c
            break
    if want is None and ctx.get("OneD", {}).get("DateOfEndOfReportingPeriod") == qe:
        want = "OneD"           # bank filings carry no start date; "OneD" is the quarter by NSE's convention
    if want is None:
        return None

    def val(*tags):
        for t in tags:
            m = re.search(r'<[\w-]+:' + t + r' contextRef="' + re.escape(want) + r'"[^>]*>([-\d.Ee+]+)<', xml)
            if m:
                return float(m.group(1)) / 1e7
        return None
    sales = val("RevenueFromOperations", "IncomeFromOperations", "InterestEarned", "TotalIncome", "Income")
    np_ = val("ProfitLossForPeriod", "ProfitLossForThePeriod", "NetProfitLossForThePeriod",
              "ProfitLossFromOrdinaryActivitiesAfterTax")
    if sales is None or np_ is None or sales <= 0:
        return None
    return sales, np_


def missing_quarters(q, since="2012-03-31"):
    """Quarter ends still blank after the Screener sources. Includes blanks that look explained by a half-yearly
    result: a real quarterly filing on NSE beats that guess (a lone missing Dec quarter otherwise makes the
    Mar quarter look like a half-year; 29 of 192 half-year pairs did not match the annual sales)."""
    m = q.sales.isna()
    return [d for d in q.index[m] if d >= __import__("pandas").Timestamp(since)]


def nse_fill(names=None, retry=False):
    import pandas as pd
    from canslim import data, events_dl
    F = data.fundamentals()
    todo = {s: missing_quarters(v["q"]) for s, v in F.items() if names is None or s in names}
    todo = {s: m for s, m in todo.items() if m}
    print(len(todo), "companies with", sum(map(len, todo.values())), "quarters still missing", flush=True)
    t0, got_all = time.time(), 0
    for i, (s, miss) in enumerate(todo.items(), 1):
        f = fu.path_for(s)
        d = json.loads(f.read_text())
        have = d.get("nse_q") or {}
        tried = set() if retry else set(d.get("nse_tried") or [])
        miss = [m for m in miss if f"{m:%Y-%m-%d}" not in have and f"{m:%Y-%m-%d}" not in tried]
        if not miss:
            continue
        try:
            lst = events_dl.get(f"corporates-financial-results?index=equities&symbol={quote_sym(s)}&period=Quarterly")
        except Exception as e:
            print(f"[{i}/{len(todo)}] {s}: list failed ({e})", flush=True)
            continue
        pref = "Consolidated" if d.get("basis") == "consolidated" else "Non-Consolidated"
        got = 0
        for m in miss:
            fil = [x for x in lst if pd.Timestamp(x.get("toDate")) == m and str(x.get("xbrl", "")).startswith("http")
                   and not str(x.get("xbrl", "")).endswith("/-")]       # old-format filings have no XBRL file
            fil.sort(key=lambda x: (x.get("consolidated") != pref, pd.Timestamp(x.get("filingDate") or "2100")))
            for x in fil:
                try:
                    xml = events_dl._s.get(x["xbrl"], timeout=60).text
                    time.sleep(1.0)
                except Exception:
                    continue
                r = _xbrl_figures(xml, m)
                if r:
                    have[f"{m:%Y-%m-%d}"] = {"sales": round(r[0], 4), "np": round(r[1], 4),
                                             "filed": x.get("filingDate"), "nature": x.get("consolidated")}
                    got += 1
                    break
            tried.add(f"{m:%Y-%m-%d}")
        d["nse_q"], d["nse_tried"] = have, sorted(tried)
        f.write_text(json.dumps(d))
        got_all += got
        el = time.time() - t0
        print(f"[{i}/{len(todo)}] {s:<14} missing {len(miss):2d} filled {got:2d}  total filled {got_all}  "
              f"eta {el / i * (len(todo) - i) / 60:.0f}m", flush=True)


def quote_sym(s):
    """file name -> NSE symbol for the API ('&' is stored as 'and', e.g. MandM -> M&M)."""
    from urllib.parse import quote
    global _AMP
    if "_AMP" not in globals():
        import pandas as pd
        cm = pd.read_csv(fu.FUND.parent / "NSE_CM.csv", header=None, dtype=str)
        syms = {fu.screener_name(x) for x in cm[9].dropna() if str(x).startswith("NSE:") and "&" in str(x)}
        _AMP = {x.replace("&", "and"): x for x in syms}
    return quote(_AMP.get(s, s))


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--nse"]:
        nse_fill(args[1:] or None)
    else:
        if args:
            names = args
        else:
            names = [f.stem for f in fu.FUND.glob("*.json") if not f.name.startswith("_")
                     and (json.loads(f.read_text()).get("basis") == "consolidated") and holes(f.stem)]
        print(len(names), "companies", flush=True)
        main(names)
