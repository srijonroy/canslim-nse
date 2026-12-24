"""Big investors' holdings from BSE shareholding filings (every holder of 1%+; canslim/shp.py "named").

For each well-known investor, and every other individual / company / AIF holding 1%+ of 4 or more companies:
the latest filed quarter's stakes, their rough value (stake x market cap, rescaled to the last close) and the change vs the
previous quarter (new, up, down, same; and stakes that dropped below 1%, shown as "out (<1%)").
Also the 1%+ stakes of the most consistent mutual funds (data/funds/mf_rank.csv, canslim/mfrank.py).
Only stakes of 1% or more are ever disclosed, so smaller positions are invisible.

usage: python -m canslim.superstars      (writes data/research/big_investors.md and data/research/big_investors.csv)
"""
import json
import re

import pandas as pd

from canslim.data import ROOT

SHP, FUND, PRICES = ROOT / "data" / "shp", ROOT / "data" / "fundamentals", ROOT / "data" / "prices"
OUT_MD, OUT_CSV = ROOT / "data" / "research" / "big_investors.md", ROOT / "data" / "research" / "big_investors.csv"
MF, SKIP_IDS = "10041", {"10131"}                      # 10131 = IEPF (government unclaimed-share fund)
PEOPLE = {"10133", "10129", "10137", "10043", "10071", "10075"}   # individuals, relatives, companies, AIFs (not FPIs, insurers)
NOT_NAMES = re.compile(r"^(CLEARING MEMBERS?|BODIES CORPORATE|HUF|TRUSTS?|LLP|FOREIGN INDIVIDUALS OR NRI|NRI|IEPF|"
                       r"OTHERS?|ANY OTHER.*|ESOS.*|EMPLOYEE.*|UNCLAIMED.*|SUSPENSE.*|DIRECTORS? AND RELATIVES?|QUALIFIED INSTITUTIONAL BUYERS?|"
                       r"OVERSEAS CORPORATE BOD(Y|IES)|FIRMS?|PARTNERSHIP FIRMS?|BODY CORPORATE|ALTERNATE INVESTMENT FUNDS?)$")
# well-known investors: name patterns -> label (personal names and their investment companies)
KNOWN = [
    (r"ASHISH (RAMESHCHANDRA )?KACHOLIA|BENGAL FINANCE", "Ashish Kacholia"),
    (r"VIJAY KISHANLAL KEDIA|KEDIA SECURITIES|VIJAY KEDIA", "Vijay Kedia"),
    (r"MUKUL MAHAVIR AGRAWAL|MUKUL AGRAWAL|PARAM CAPITAL", "Mukul Agrawal"),
    (r"DOLLY (RAJIV )?KHANNA", "Dolly Khanna"),
    (r"ABAKKUS", "Sunil Singhania (Abakkus)"),
    (r"PORINJU|EQUITY INTELLIGENCE", "Porinju Veliyath"),
    (r"RADHAKISHAN (SHIVKISHAN )?DAMANI|DERIVE TRADING|BRIGHT STAR INVESTMENTS", "Radhakishan Damani"),
    (r"REKHA (RAKESH )?JHUNJHUNWALA|RAKESH (RADHEYSHYAM )?JHUNJHUNWALA|RARE (INVESTMENTS|ENTERPRISES|EQUITY|CP FUND)|"
     r"(ARYAMAN|ARYAVIR|NISHTHA) JHUNJHUNWALA", "Jhunjhunwala family (Rare)"),
    (r"ASHISH DHAWAN", "Ashish Dhawan"),
    (r"PABRAI", "Mohnish Pabrai"),
    (r"AKASH BHANSHALI", "Akash Bhanshali"),
    (r"MADHUSUDAN (MURLIDHAR )?KELA|MADHULIKA? KELA|SINGULARITY", "Madhusudan Kela"),
    (r"ANIL KUMAR GOEL", "Anil Kumar Goel"),
    (r"NEMISH (S )?SHAH|ENAM (SECURITIES|HOLDINGS|INVESTMENT)", "Nemish Shah (Enam)"),
    (r"HELIOS", "Samir Arora (Helios)"),
    (r"SATPAL KHATTAR", "Satpal Khattar"),
    (r"SUNIL (KUMAR )?SINGHANIA", "Sunil Singhania"),
    (r"MALABAR INDIA FUND|MALABAR VALUE FUND", "Malabar Investments"),
]
KNOWN_RE = [(re.compile(p), lab) for p, lab in KNOWN]


def norm(s: str) -> str:
    s = re.sub(r"[^A-Z0-9& ]", " ", s.upper())
    return re.sub(r"\s+", " ", s).strip()


def scale(sym: str):
    """(market cap in Rs Cr at the last close, last close date) from the fundamentals file and our prices."""
    try:
        t = json.loads((FUND / f"{sym}.json").read_text(encoding="utf-8")).get("top") or {}
        mc, px = float(t.get("Market Cap") or 0), float(t.get("Current Price") or 0)
    except Exception:
        return None
    if not mc or not px:
        return None
    f = PRICES / f"NSE_{sym}-EQ.parquet"
    if f.exists():
        c = pd.read_parquet(f).close.dropna()
        if len(c):
            return mc * float(c.iloc[-1]) / px
    return mc


def stakes() -> pd.DataFrame:
    """One row per (company, holder) in each company's latest and previous filed quarter with named holders."""
    rows = []
    for f in SHP.glob("*.json"):
        if f.stem == "bse_scrips":
            continue
        try:
            d = json.loads(f.read_text())
        except Exception:
            continue
        qs = sorted((int(k) for k, v in d.items() if v.get("named")), reverse=True)[:2]
        for rank, q in enumerate(qs):
            for fid, name, pct in d[str(q)]["named"]:
                n = norm(name)
                if str(fid) in SKIP_IDS or not n or NOT_NAMES.match(n) or pct <= 0:
                    continue
                rows.append({"symbol": f.stem, "q": q, "latest": rank == 0, "cat": str(fid), "name": n, "pct": pct})
    return pd.DataFrame(rows)


def label(n: str) -> str | None:
    for r, lab in KNOWN_RE:
        if r.search(n):
            return lab
    return None


def build():
    from canslim.shp import q_end
    S = stakes()
    if S.empty:
        return "no named holders collected yet", pd.DataFrame()
    S["who"] = S.name.map(label)
    S.loc[S.who.isna() & S.cat.ne(MF), "who"] = S.name        # everyone else: by exact name
    cur, prev = S[S.latest], S[~S.latest]
    cur = cur.groupby(["who", "symbol"], as_index=False).agg(pct=("pct", "sum"), q=("q", "max"), cat=("cat", "first"))
    prev = prev.groupby(["who", "symbol"], as_index=False).agg(prev_pct=("pct", "sum"))
    T = cur.merge(prev, on=["who", "symbol"], how="outer")
    has_prev = set(S[~S.latest].symbol)
    mc = {s: scale(s) for s in T.symbol.unique()}
    T["value_cr"] = T.apply(lambda r: (r.pct if pd.notna(r.pct) else 0) / 100 * (mc.get(r.symbol) or 0), axis=1)

    def change(r):
        if pd.isna(r.pct):
            return "out (<1%)"
        if r.symbol not in has_prev:
            return ""
        if pd.isna(r.prev_pct):
            return "new"
        return "up" if r.pct > r.prev_pct + 0.05 else ("down" if r.pct < r.prev_pct - 0.05 else "same")
    T["change"] = T.apply(change, axis=1)
    T["quarter"] = T.q.map(lambda q: f"{q_end(int(q)):%b %Y}" if pd.notna(q) else "")
    known = set(lab for _, lab in KNOWN)
    held = T[T.pct.notna()]
    n_hold = held.groupby("who").size()
    people = set(S[S.cat.isin(PEOPLE)].who)
    big = [w for w in n_hold.index if w in known or (n_hold[w] >= 4 and w in people)]
    T = T[T.who.isin(big)].copy()
    tot = T[T.pct.notna()].groupby("who").value_cr.sum()
    tot = pd.concat([tot[tot.index.isin(known)].sort_values(ascending=False),
                     tot[~tot.index.isin(known)].sort_values(ascending=False)])          # well-known names first
    lines = ["# Big investors' holdings (BSE filings, stakes of 1% or more)", "",
             "Value = stake x market cap at the last close (rough). Change = vs the company's previous filed quarter. "
             "Only 1%+ stakes are disclosed, so smaller positions are invisible. Well-known investors first, then other "
             "individuals, companies and AIFs with 1%+ of 4 or more companies. Research only, not advice.", ""]
    for w in tot.index:
        t = T[T.who == w].sort_values(["value_cr", "pct"], ascending=False)
        h = t[t.pct.notna()]
        star = " (well known)" if w in known else ""
        lines += [f"## {w}{star}: {len(h)} stakes, about Rs {tot[w]:,.0f} Cr", "",
                  "| stock | stake | value (Rs Cr) | change | quarter |", "|---|---|---|---|---|"]
        lines += [f"| {r.symbol} | {r.pct:.2f}% | {r.value_cr:,.0f} | {r.change} | {r.quarter} |" for r in h.itertuples()]
        out = t[t.pct.isna()]
        if len(out):
            lines += [f"| {r.symbol} | was {r.prev_pct:.2f}% | | out (<1%) | |" for r in out.itertuples()]
        lines.append("")
    lines += funds_section(S, mc, q_end)
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")
    T.to_csv(OUT_CSV, index=False)
    return f"{len(tot)} investors, {int(T.pct.notna().sum())} stakes -> {OUT_MD.name}", tot


def funds_section(S, mc, q_end) -> list:
    """1%+ stakes of the most consistent funds (top 10 of mf_rank.csv), matched on the fund's name in the filings."""
    f = ROOT / "data" / "funds" / "mf_rank.csv"
    if not f.exists():
        return []
    R = pd.read_csv(f).head(10)
    M = S[S.latest & S.cat.eq(MF)]
    out = ["# Most consistent funds: their 1%+ stakes", "",
           "Funds hold many more stocks than these; filings only name holders of 1%+ of a company.", ""]
    for r in R.itertuples():
        core = norm(re.sub(r"\s*-?\s*direct plan.*", "", r.fund, flags=re.I)).replace(" FUND", "")
        toks = [t for t in core.split() if t not in {"INDIA", "THE", "AND", "&"}]
        hit = M[M.name.map(lambda n: all(t in n.split() or t in n for t in toks))]
        hit = hit.groupby("symbol", as_index=False).pct.sum().sort_values("pct", ascending=False)
        out += [f"## {core.title()}: {len(hit)} stakes of 1%+", ""]
        if len(hit):
            out += ["| stock | stake | value (Rs Cr) |", "|---|---|---|"]
            out += [f"| {h.symbol} | {h.pct:.2f}% | {h.pct / 100 * (mc.get(h.symbol) or scale(h.symbol) or 0):,.0f} |" for h in hit.itertuples()]
        out.append("")
    return out


if __name__ == "__main__":
    msg, tot = build()
    print(msg)
    print(tot.head(25).round(0).to_string() if len(tot) else "")
