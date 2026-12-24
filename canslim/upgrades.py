"""Experimental paper portfolio: half in stocks whose credit rating was just upgraded, half in the momentum + gold portfolio.

(User, 2026-12-20: find a system better than the index. Study: studies/better_system, plans data/tune/better-system/PLAN2.md.)
Upgrades half
  signal   NSE filing that says "upgrad" under the heading "credit rating", or "rating" plus a rating agency; the first in 180 days.
           Counts at the close of the first session on/after the filing. 750 most traded stocks, price Rs 20+
  buy      next open, 5% of this half each, at most 20 stocks, best 6-month rise first; idle money sits in GOLDBEES
  sell     after 248 sessions (about a year). No stop-loss. 0.3% a side on stocks, 0.1% on gold
Momentum + gold half: canslim/momgold.py, unchanged. The halves are set back to equal at the first close of each month.
The upgrades half is replayed from a year before START, so on START it holds what it would have held if it had been running.
No hindsight from the first build on: each signal is stored once with the day it was found, acts from that day, and is ignored
when it is found more than 5 sessions late. Signals of the first build are assumed found the same evening. Nothing is ever ordered.

usage: python -m canslim.upgrades
"""
import json
import re

import numpy as np
import pandas as pd

from canslim import db
from canslim.data import ROOT, adjust
from canslim.momgold import COST, GOLD_COST, GOLD_FILE, START

WARM, CAPITAL, N, HOLD, POOL, QUIET, LATE, COOL, MIX_COST = "2025-09-30", 1_000_000.0, 20, 248, 750, 180, 5, 10, 0.004
ANN = ROOT / "data" / "events" / "ann"
AGENCY = re.compile(r"crisil|icra|\bcare\b|care ratings|india ratings|ind-ra|fitch|brickwork|\bbwr\b|acuit|smera|infomerics|moody|credit rating")
SCHEMA = """
CREATE TABLE IF NOT EXISTS upgrade_signals(
  date TEXT, symbol TEXT, filed TEXT, ret6 REAL, ok INTEGER, txt TEXT, found TEXT, PRIMARY KEY(date, symbol));
CREATE TABLE IF NOT EXISTS upgrades_equity(
  date TEXT PRIMARY KEY, equity REAL, upgrades REAL, momgold REAL, stocks REAL, gold REAL, n_pos INTEGER, nifty500 REAL, nifty50 REAL);
CREATE TABLE IF NOT EXISTS upgrades_trades(
  symbol TEXT, entry_date TEXT, entry REAL, exit_date TEXT, exit REAL, ret REAL, weight REAL, sessions INTEGER, status TEXT);
CREATE TABLE IF NOT EXISTS upgrades_pending(signal_date TEXT, symbol TEXT, side TEXT);
"""


def filings(files) -> pd.DataFrame:
    """Every filing that reports a rating upgrade: sym, pub, txt."""
    out = []
    for f in files:
        for x in json.loads(f.read_text(encoding="utf-8")):
            head = (x.get("desc") or "").strip().lower()
            txt = ((x.get("desc") or "") + " | " + (x.get("attchmntText") or "")).lower()
            if "upgrad" in txt and x.get("symbol") and ("credit rating" in head or ("rating" in txt and AGENCY.search(txt))):
                out.append((x["symbol"].strip(), x["an_dt"], txt[:500]))
    d = pd.DataFrame(out, columns=["sym", "pub", "txt"])
    d["pub"] = pd.to_datetime(d["pub"], format="%d-%b-%Y %H:%M:%S", errors="coerce")
    return d.dropna(subset=["pub"]).sort_values("pub", kind="stable").reset_index(drop=True)


def first_only(d: pd.DataFrame) -> pd.DataFrame:
    return d[~(d.groupby("sym")["pub"].diff() <= pd.Timedelta(days=QUIET))]


def simulate(signals: dict, opens: pd.DataFrame, closes: pd.DataFrame, gold: pd.DataFrame, n=N, hold=HOLD, cost=COST, gone=None) -> dict:
    """The upgrades half, starting with 1 rupee. signals: {day: [symbols, best first]}; gold: open / close.
    gone: {symbol: last day it ever traded}; a holding is written down by half after it."""
    days = closes.index
    gc = gold.close.reindex(gold.index.union(days)).ffill().reindex(days)
    go = gold.open.reindex(days).fillna(gc)
    cash, gu, pos, last, todo, sell = 1.0, 0.0, {}, {}, [], set()
    eq, trades = [], []
    for i, d in enumerate(days):
        o, c = opens.loc[d], closes.loc[d]
        g = go.iloc[i] if np.isfinite(go.iloc[i]) else None
        before = gu * g if g else 0.0
        idle = cash + before
        for s in list(pos):
            h, px = pos[s], None
            if gone and s in gone and d > gone[s]:
                px, net = h["px"] / 2, h["px"] / 2
            elif s in sell and np.isfinite(o.get(s, np.nan)):
                px, net = o[s], o[s] * (1 - cost)
            if px is not None:
                idle += h["units"] * net
                last[s] = i
                trades.append({**h, "exit_date": d, "exit": px, "ret": h["units"] * net / h["paid"] - 1, "sessions": i - h["i"],
                               "status": "closed"})
                sell.discard(s)
                del pos[s]
        worth = idle + sum(h["units"] * h["px"] for h in pos.values())
        for s in todo:
            if s in pos or len(pos) >= n or not np.isfinite(o.get(s, np.nan)) or idle < worth / n * 0.5:
                continue
            paid = min(worth / n, idle - GOLD_COST * before)
            pos[s] = {"symbol": s, "entry_date": d, "entry": o[s], "units": paid * (1 - cost) / o[s], "paid": paid, "px": o[s], "i": i}
            idle -= paid
        if g:
            idle -= abs(idle - before) * GOLD_COST
            gu, cash = idle / g, 0.0
        else:
            cash = idle
        for s, h in pos.items():
            if np.isfinite(c.get(s, np.nan)):
                h["px"] = c[s]
        st, gv = sum(h["units"] * h["px"] for h in pos.values()), cash + (gu * gc.iloc[i] if g else 0.0)
        eq.append({"date": d, "equity": st + gv, "stocks": st, "gold": gv, "n_pos": len(pos)})
        sell |= {s for s, h in pos.items() if i - h["i"] >= hold}
        todo = [s for s in signals.get(d, []) if s not in pos and i - last.get(s, -99) > COOL]
    total = eq[-1]["equity"]
    held = [{**h, "exit_date": None, "exit": h["px"], "ret": h["units"] * h["px"] / h["paid"] - 1, "sessions": len(days) - 1 - h["i"],
             "weight": h["units"] * h["px"] / total, "status": "open"} for h in pos.values()]
    return {"eq": pd.DataFrame(eq).set_index("date"), "trades": trades + held, "buy": todo, "sell": sorted(sell)}


def halves(a: pd.Series, b: pd.Series, cost=MIX_COST) -> pd.DataFrame:
    """Value of two halves that start equal (total 1) and are set back to equal at each month's first close."""
    ra, rb, m = a.pct_change().fillna(0).values, b.pct_change().fillna(0).values, a.index.month
    x, y, out = 0.5, 0.5, []
    for i in range(len(ra)):
        if i and m[i] != m[i - 1]:
            t = x + y
            x = y = (t - abs(x - t / 2) * cost) / 2
        x, y = x * (1 + ra[i]), y * (1 + rb[i])
        out.append((x, y))
    return pd.DataFrame(out, index=a.index, columns=["a", "b"])


def store_signals(c, C: pd.DataFrame, V: pd.DataFrame, d: pd.DataFrame, since=WARM) -> int:
    """New upgrades among the filings `d`, judged with prices up to their own signal day only."""
    first, days, have = not c.execute("SELECT COUNT(*) FROM upgrade_signals").fetchone()[0], C.index, {}
    for s, f in c.execute("SELECT symbol, filed FROM upgrade_signals"):
        have.setdefault(s, []).append(pd.Timestamp(f))
    new = 0
    for r in first_only(d).itertuples():
        k = days.searchsorted(r.pub.normalize())
        s = next((x for x in (r.sym, r.sym.replace("&", "and")) if x in C.columns), None)
        if k >= len(days) or days[k] < pd.Timestamp(since) or s is None or any(abs((r.pub - f).days) <= QUIET for f in have.get(s, [])):
            continue
        day = days[k]
        liq = V.iloc[max(k - 125, 0):k + 1].fillna(0).median()
        f6 = C[s].iloc[max(k - 140, 0):k + 1].ffill(limit=10)
        ok = liq[s] > 0 and liq.rank(ascending=False)[s] <= POOL and C[s].iloc[k] >= 20
        ret6 = float(f6.iloc[-1] / f6.iloc[-127] - 1) if len(f6) > 126 else np.nan
        c.execute("INSERT OR IGNORE INTO upgrade_signals VALUES(?,?,?,?,?,?,?)",
                  (f"{day:%Y-%m-%d}", s, f"{r.pub:%Y-%m-%d %H:%M}", None if ret6 != ret6 else ret6, int(bool(ok)), r.txt,
                   f"{day if first else days[-1]:%Y-%m-%d}"))
        have.setdefault(s, []).append(r.pub)
        new += 1
    c.commit()
    return new


def act_days(rows, days) -> dict:
    """{day a signal acts on: [symbols, best 6-month rise first]}. rows: (date, symbol, ret6, found)."""
    out = {}
    for d, s, r6, found in rows:
        k, f = days.get_indexer([pd.Timestamp(d)])[0], days.searchsorted(pd.Timestamp(found))
        if k >= 0 and f < len(days) and f - k <= LATE:
            out.setdefault(days[max(k, f)], []).append((-9 if r6 is None else r6, s))
    return {d: [s for _, s in sorted(x, key=lambda t: -t[0])] for d, x in out.items()}


def run(c=None, P: dict | None = None) -> dict:
    from canslim import data
    from canslim.picktrack import N50, N500, index_at, index_px
    own, c = c is None, c or db.connect()
    c.executescript(SCHEMA)
    P = P or data.panels()
    C, gold = P["close"], adjust(pd.read_parquet(GOLD_FILE))
    oldest = f"{pd.Timestamp(WARM) - pd.Timedelta(days=2 * QUIET):%Y-%m}"
    files = [f for f in sorted(ANN.glob("*.json")) if f.stem >= oldest]
    new = store_signals(c, C, C * P["volume"], filings(files))
    days = C.loc[WARM:].index
    sig = act_days(c.execute("SELECT date, symbol, ret6, found FROM upgrade_signals WHERE ok=1 ORDER BY date, symbol").fetchall(), days)
    r = simulate(sig, P["open"].loc[days], C.loc[days], gold)
    mg = pd.read_sql("SELECT date, equity FROM momgold_equity ORDER BY date", c, parse_dates=["date"]).set_index("date").equity
    U = r["eq"].loc[START:]
    if not U.index.equals(mg.index):
        raise RuntimeError(f"momentum + gold covers {len(mg)} days to {mg.index[-1]:%Y-%m-%d}, upgrades {len(U)} to {U.index[-1]:%Y-%m-%d}: run momgold first")
    H = halves(U.equity, mg) * CAPITAL
    E = pd.DataFrame({"date": U.index.strftime("%Y-%m-%d"), "equity": H.sum(axis=1).values, "upgrades": H.a.values, "momgold": H.b.values,
                      "stocks": (H.a * U.stocks / U.equity).values, "gold": (H.a * U.gold / U.equity).values, "n_pos": U.n_pos.values})
    for col, name in (("nifty500", N500), ("nifty50", N50)):
        cl = index_px(name).close
        E[col] = [index_at(cl, d) for d in U.index]
    share = H.a.iloc[-1] / H.sum(axis=1).iloc[-1]
    T = pd.DataFrame([t for t in r["trades"] if t["exit_date"] is None or t["exit_date"] >= pd.Timestamp(START)],
                     columns=["symbol", "entry_date", "entry", "exit_date", "exit", "ret", "weight", "sessions", "status"])
    T["weight"] = T.weight * share
    for k in ("entry_date", "exit_date"):
        T[k] = pd.to_datetime(T[k]).dt.strftime("%Y-%m-%d").where(T[k].notna(), None)
    last = f"{days[-1]:%Y-%m-%d}"
    Q = pd.DataFrame([{"signal_date": last, "symbol": s, "side": w} for w, x in (("BUY", r["buy"]), ("SELL", r["sell"])) for s in x])
    for name, df in (("equity", E), ("trades", T), ("pending", Q)):
        c.execute(f"DELETE FROM upgrades_{name}")
        if len(df):
            df.to_sql(f"upgrades_{name}", c, if_exists="append", index=False)
    c.commit()
    if own:
        c.close()
    seen = max(pd.to_datetime(x["an_dt"], format="%d-%b-%Y %H:%M:%S") for x in json.loads(files[-1].read_text(encoding="utf-8"))[-200:])
    stale = {"WARNING": f"newest NSE announcement is from {seen:%Y-%m-%d}"} if seen.normalize() < days[-1] else {}
    return {"as_of": last, "equity": round(E.equity.iloc[-1]), "upgrade stocks held": int(E.n_pos.iloc[-1]), "new signals": new, **stale}


if __name__ == "__main__":
    print(run())
