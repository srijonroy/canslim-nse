"""Experimental paper portfolio: the main portfolio's rules, with empty slots filled by earnings gap-ups.

(User, 2026-12-19, after the study in studies/hundred_percent; the main paper portfolio, canslim/paper.py, must stay as
it is, so this only reads the same scans.)
CAN SLIM stocks: exactly the main rules, and they come first. Slots they leave empty are filled with gap-ups:
  signal  on the first trading day on/after the results, or the one after it: open 3%+ above the previous close, close
          7%+ above it, volume 3x the 50-day average, liquid stock (the scan's own floor). Same rule as epgap.py.
  buy     at the next open, best RS first, whatever the market state, at most 3 per industry together with the rest
  sell    after a close 8% below the buy price, or 25% below the highest close since the buy once it has been in profit,
          or when a CAN SLIM stock needs the slot (the weakest gap-up goes first); no new buy for 10 scans after a sale
  a gap-up that passes every CAN SLIM rule becomes a normal CAN SLIM holding
No hindsight: the nightly run stores each signal with the date it was found (gap_signals). One that is found only later
(results reached us late, or the scan did not run) is listed but never bought. Signals up to START were worked out
afterwards and are assumed to have been found the same evening.
Rebuilt from data/canslim.db on every run. Nothing is ever ordered.

usage: python -m canslim.gapfill            rebuild the portfolio
       python -m canslim.gapfill history    first fill gap_signals for all stored scans up to START
"""
import sys

import numpy as np
import pandas as pd

from canslim import db
from canslim.cashfund import MIN_MOVE, load
from canslim.epgap import GAP_CLOSE, GAP_OPEN, VOL_X
from canslim.holdings import SELL_CONFIRM, STOP
from canslim.paper import BUY_STATES, CAPITAL, COST, KEEP_RANK, MAX_PER_GROUP, N, close_on, next_open, ohlc
from canslim.picktrack import N50, N500, index_at, index_px

START = "2026-12-18"                      # last scan before this portfolio existed
TRAIL, COOL, LOOK_BACK = 0.25, 10, 5      # LOOK_BACK: sessions the nightly run re-checks for signals found late

SCHEMA = """
CREATE TABLE IF NOT EXISTS gap_signals(
  date TEXT, symbol TEXT, rs REAL, industry TEXT, day_gain REAL, volume_x REAL, found TEXT, PRIMARY KEY(date, symbol));
CREATE TABLE IF NOT EXISTS gapfill_equity(
  date TEXT PRIMARY KEY, equity REAL, cash REAL, n_pos INTEGER, n_gap INTEGER, market TEXT, nifty500 REAL, nifty50 REAL);
CREATE TABLE IF NOT EXISTS gapfill_trades(
  symbol TEXT, kind TEXT, bought_as TEXT, signal_date TEXT, entry_date TEXT, entry REAL, shares REAL, invested REAL,
  exit_signal_date TEXT, exit_date TEXT, exit REAL, value REAL, pnl REAL, ret REAL, why TEXT, status TEXT, price_date TEXT);
CREATE TABLE IF NOT EXISTS gapfill_pending(signal_date TEXT, symbol TEXT, side TEXT, reason TEXT);
"""


def signals(P: dict, U: pd.DataFrame, rs_ibd: pd.DataFrame, known: dict, days) -> pd.DataFrame:
    """Gap-ups on `days` (dates in the price panels). known: {symbol: dates on which its results became known}."""
    C, ix = P["close"], P["close"].index
    col = {s: j for j, s in enumerate(C.columns)}
    want = {i for i in ix.get_indexer(pd.DatetimeIndex(days)) if i > 0}
    if not want:
        return pd.DataFrame()
    a = max(min(want) - 60, 0)
    o, c, v = (P[k].iloc[a:] for k in ("open", "close", "volume"))
    pc, vx = c.shift(1), v / v.rolling(50, min_periods=40).mean().shift(1)
    hit = ((o >= GAP_OPEN * pc) & (c >= GAP_CLOSE * pc) & (vx >= VOL_X)).values
    rows = []
    for s, dates in known.items():
        if s not in col:
            continue
        j, seen = col[s], set()
        for p0 in ix.searchsorted(pd.to_datetime(pd.Series(dates).dropna()).values):
            for p in (p0, p0 + 1):
                if a <= p < len(ix) and hit[p - a, j]:
                    seen.add(p)
                    break
        rows += [(p, s) for p in seen & want]
    out = []
    for p, s in sorted(rows):
        d, u = ix[p], U.loc[ix[p]].reindex(C.columns).fillna(False).astype(bool)
        if u[s]:
            rs = rs_ibd.loc[d].where(u).rank(pct=True).get(s, np.nan)
            out.append({"date": f"{d:%Y-%m-%d}", "symbol": s, "rs": None if rs != rs else float(rs * 99),
                        "day_gain": float(c.at[d, s] / pc.at[d, s] - 1), "volume_x": float(vx.at[d, s])})
    return pd.DataFrame(out)


def store_signals(c, P, U, rs_ibd, fund: dict, days, found: str | None = None) -> int:
    """found: the scan date that sees them (nightly run); None = assume each was found on its own evening."""
    c.executescript(SCHEMA)
    S = signals(P, U, rs_ibd, {s: f["q"]["known"] for s, f in fund.items() if "q" in f}, days)
    before = c.execute("SELECT COUNT(*) FROM gap_signals").fetchone()[0]
    for r in S.itertuples():
        c.execute(f"INSERT OR {'IGNORE' if found else 'REPLACE'} INTO gap_signals VALUES(?,?,?,?,?,?,?)",
                  (r.date, r.symbol, r.rs, fund[r.symbol].get("industry"), r.day_gain, r.volume_x, found or r.date))
    c.commit()
    return c.execute("SELECT COUNT(*) FROM gap_signals").fetchone()[0] - before


def simulate(passing: dict, market: dict, industry, gaps: dict, opens=next_open, closes=close_on, fund=None,
             give_way: bool = True, add_money: bool = False,
             sell_on: set | None = None, weekly_stop: bool = False, strong: set | None = None,
             top_from: str | None = None, may_hold: dict | None = None) -> dict:
    """passing: {scan date: [symbols that pass every rule, best rank first]}; gaps: {scan date: [gap-ups, best first]}.
    With gaps = {} this is the main portfolio. fund (cashfund.Fund): idle cash sits in it, handled as in cashfund.simulate.
    give_way=False: a gap-up is never sold to make room for a CAN SLIM stock, which then waits for a free slot.
    add_money=True: nobody waits and no gap-up is sold to make room. CAN SLIM stocks have N slots of their own, and new money is put in
    when the cash runs out. eq then has `added` (money put in so far) and `unit` (time-weighted value of one rupee).
    sell_on: scan dates on which a CAN SLIM stock may be sold for failing the rules, at the first failing check (None = daily, after
    SELL_CONFIRM failing scans). weekly_stop: its 8% stop is checked on those dates only too.
    top_from: first scan from which a stock the rules pick is never skipped or cut for lack of money: new money pays the rest of its slot, all other rules stay
    (user, 2026-12-24). A slot is then a tenth of what the first CAPITAL has become, so added money does not make the next buys bigger. Look at `added` and `unit` then, not at equity.
    may_hold: {scan date: symbols} a CAN SLIM stock only counts as failing on days it is not in here (canslim/holdlonger.py: fails two or more rules). Buying is unchanged.
    strong: {(scan date, symbol)} gap-ups that are bought at once, before the list's new stocks and in any market state; if all N slots are
    taken, the holding with the smallest gain since it was bought is sold for them (canslim/strongjump.py; not for add_money). Returns eq, trades, buy [(symbol, kind)], sell {symbol: why}."""
    cash, pos, buy, sell, prev, last_exit = CAPITAL, {}, [], {}, None, {}
    units, fresh = 0.0, 0.0                              # settled fund units / bought on the last fund trading day
    added, unit, worth = CAPITAL, 1.0, CAPITAL
    eq, trades = [], []
    for k, (d, ok) in enumerate(passing.items()):
        day, flow = pd.Timestamp(d), 0.0
        top_up = top_from is not None and prev is not None and prev >= top_from
        if prev is not None:
            def fill(s):
                f = opens(s, prev)
                return f if f and f[0] <= day else None
            for s in list(sell):
                if not (f := fill(s)):
                    continue                                 # no trade yet: tried again at the next scan
                h = pos.pop(s)
                got = h["shares"] * f[1] * (1 - COST)
                cash += got
                last_exit[s] = k
                trades.append({**h, "exit_date": f"{f[0]:%Y-%m-%d}", "exit": f[1], "value": got,
                               "pnl": got - h["invested"], "ret": f[1] / h["entry"] * (1 - COST) ** 2 - 1,
                               "why": sell.pop(s), "status": "closed"})
            t = fund.next(prev) if fund else None
            t = t if t and t[0] <= day else None
            equity = cash + sum(h["shares"] * closes(s, prev) for s, h in pos.items())
            if fund:
                equity += (units + fresh) * fund.close(prev)
            slot = CAPITAL * unit / N if top_up else equity / (max(N, len(pos)) if add_money else N)
            free_cash = cash + (units * t[1] * (1 - fund.cost) if t else 0.0)
            for s, kind in buy:
                if s in pos or not (f := fill(s)):
                    continue
                if top_up and len(pos) >= N + len(sell):
                    continue
                if (add_money or top_up) and free_cash < slot:           # new money, only as much as is missing
                    flow += slot - free_cash
                    cash += slot - free_cash
                    free_cash = slot
                if free_cash < slot * 0.5 or (not add_money and len(pos) >= N + len(sell)):
                    continue
                spend = min(slot, free_cash)
                pos[s] = {"symbol": s, "kind": kind, "bought_as": kind, "signal_date": prev, "entry_date": f"{f[0]:%Y-%m-%d}",
                          "entry": f[1], "shares": spend * (1 - COST) / f[1], "invested": spend, "nfail": 0, "peak": f[1],
                          "exit_signal_date": None}
                cash -= spend
                free_cash -= spend
            if t:
                if cash < -1e-6:                             # sell just enough of the fund to pay for the stocks
                    units -= min(units, -cash / (t[1] * (1 - fund.cost)))
                    cash = 0.0
                units, fresh = units + fresh, 0.0
                if cash > equity * MIN_MOVE:
                    fresh, cash = cash * (1 - fund.cost) / t[1], 0.0
        px = {s: closes(s, d) for s in pos}
        parked = (units + fresh) * fund.close(d) if fund else 0.0
        total = cash + parked + sum(h["shares"] * px[s] for s, h in pos.items())
        added, unit, worth = added + flow, unit * total / (worth + flow), total
        eq.append({"date": d, "added": added, "unit": unit, "fund": parked, "equity": cash + parked + sum(h["shares"] * px[s] for s, h in pos.items()), "cash": cash,
                   "n_pos": len(pos), "n_gap": sum(h["kind"] == "gap-up" for h in pos.values()), "market": market.get(d)})
        rank = {s: i for i, s in enumerate(ok, 1)}
        for s, h in pos.items():
            h["peak"] = max(h["peak"], px[s])
            if s in sell:
                continue
            if h["kind"] == "gap-up" and s in rank:
                h["kind"], h["nfail"] = "CAN SLIM", 0
            check = sell_on is None or d in sell_on or h["kind"] == "gap-up"
            if px[s] <= h["entry"] * (1 - STOP) and (check or not weekly_stop):
                sell[s] = f"{STOP:.0%} stop"
            elif h["kind"] == "gap-up":
                if h["peak"] > h["entry"] and px[s] <= h["peak"] * (1 - TRAIL):
                    sell[s] = f"{TRAIL:.0%} below its high"
            else:
                fine = rank.get(s, KEEP_RANK + 1) <= KEEP_RANK if may_hold is None else s in may_hold[d]
                h["nfail"] = 0 if fine else h["nfail"] + 1
                if h["nfail"] >= SELL_CONFIRM and sell_on is None:
                    sell[s] = (f"rank > {KEEP_RANK}" if s in rank else "fails a rule" if may_hold is None else "fails 2 or more rules") + f" ({SELL_CONFIRM} scans in a row)"
                elif h["nfail"] and sell_on is not None and check:
                    sell[s] = (f"rank > {KEEP_RANK}" if s in rank else "fails a rule") + " (weekly check)"
        kept, groups, want = [s for s in pos if s not in sell], {}, []

        def count(s):
            g = industry(s, d)
            groups[g] = groups.get(g, 0) + 1

        def full(s):
            g = industry(s, d)
            return bool(g) and groups.get(g, 0) >= MAX_PER_GROUP
        free = N - (sum(pos[s]["kind"] == "CAN SLIM" for s in kept) if add_money else len(kept))
        early = []
        if strong:
            for s in kept:
                count(s)
            for s in gaps.get(d, []):
                if (d, s) not in strong or s in pos or full(s) or k - last_exit.get(s, -999) <= COOL:
                    continue
                if free <= 0:
                    if not kept:
                        break
                    w = min(kept, key=lambda x: px[x] / pos[x]["entry"])
                    sell[w] = "made room for a strong results jump"
                    kept.remove(w)
                    groups[industry(w, d)] -= 1
                    free += 1
                early.append(s)
                count(s)
                free -= 1
            groups.clear()
        if market.get(d) in BUY_STATES:
            for s in kept + early:
                count(s)
            for s in ok:
                if len(want) >= N:
                    break
                if s not in pos and s not in early and not full(s):
                    want.append(s)
                    count(s)
            weakest = sorted((s for s in kept if pos[s]["kind"] == "gap-up"), key=lambda s: px[s] / pos[s]["entry"])
            for s in weakest[:max(len(want) - free, 0)] if give_way and not add_money else []:
                sell[s] = "gave its slot to a CAN SLIM stock"
                free += 1
        buy = [(s, "gap-up") for s in early] + [(s, "CAN SLIM") for s in want[:max(free, 0)]]
        free = N - len([s for s in pos if s not in sell]) - len(buy)
        groups.clear()
        for s in [s for s in pos if s not in sell] + [s for s, _ in buy]:
            count(s)
        taken = {s for s, _ in buy}
        for s in gaps.get(d, []):
            if free <= 0:
                break
            if s not in pos and s not in taken and k - last_exit.get(s, -999) > COOL and not full(s):
                buy.append((s, "gap-up"))
                count(s)
                free -= 1
        for s in sell:
            pos[s]["exit_signal_date"] = pos[s]["exit_signal_date"] or d
        prev = d
    for s, h in pos.items():
        p = closes(s, prev)
        trades.append({**h, "exit_date": None, "exit": p, "value": h["shares"] * p, "pnl": h["shares"] * p - h["invested"],
                       "ret": p / h["entry"] * (1 - COST) - 1, "status": "open",
                       "why": "sold at the next open: " + sell[s] if s in sell
                       else f"failing {h['nfail']} of {SELL_CONFIRM} scans" if h["nfail"] else ""})
    return {"eq": eq, "trades": trades, "buy": buy, "sell": sell}


def run(c=None) -> dict:
    own = c is None
    c = c or db.connect()
    c.executescript(SCHEMA)
    passing, market, industry = load(c)
    last = list(passing)[-1]
    gaps, ind = {}, {}
    for d, s, g, found in c.execute("SELECT date, symbol, industry, found FROM gap_signals ORDER BY date, rs DESC, symbol"):
        ind[s] = g
        if found == d:
            gaps.setdefault(d, []).append(s)
    r = simulate(passing, market, lambda s, d: industry(s, d) or ind.get(s), gaps)
    for h in r["trades"]:
        h["price_date"] = f"{ohlc(h['symbol']).close.loc[:pd.Timestamp(last)].dropna().index[-1]:%Y-%m-%d}"
    E = pd.DataFrame(r["eq"]).drop(columns=["fund", "added", "unit"])
    for col, name in (("nifty500", N500), ("nifty50", N50)):
        cl = index_px(name).close
        E[col] = [index_at(cl, d) for d in E.date]
    P = pd.DataFrame([{"signal_date": last, "symbol": s, "side": "BUY", "reason": k} for s, k in r["buy"]] +
                     [{"signal_date": last, "symbol": s, "side": "SELL", "reason": w} for s, w in r["sell"].items()])
    T = pd.DataFrame(r["trades"]).drop(columns=["nfail", "peak"], errors="ignore")
    for name, df in (("equity", E), ("trades", T), ("pending", P)):
        c.execute(f"DELETE FROM gapfill_{name}")
        if len(df):
            df.to_sql(f"gapfill_{name}", c, if_exists="append", index=False)
    c.commit()
    if own:
        c.close()
    return {"as_of": last, "equity": round(E.equity.iloc[-1]), "positions": int(E.n_pos.iloc[-1]),
            "gap-ups held": int(E.n_gap.iloc[-1]), "gap-ups bought": sum(t["bought_as"] == "gap-up" for t in r["trades"]),
            "signals on time": sum(map(len, gaps.values()))}


def history():
    from canslim import data, factors
    c = db.connect()
    days = [r[0] for r in c.execute("SELECT DISTINCT date FROM snapshot WHERE date<=? ORDER BY date", [START])]
    P = data.panels()
    F = factors.price_factors(P)
    print("signals stored:", store_signals(c, P, factors.universe_mask(P, F), F["rs_ibd"], data.fundamentals(), days))
    c.close()


if __name__ == "__main__":
    if sys.argv[1:] == ["history"]:
        history()
    print(run())
