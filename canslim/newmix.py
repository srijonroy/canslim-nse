"""Paper portfolio "New mix": our stock system + gold futures on top + Bitcoin only while it is rising. Started with Rs 10 lakh on 1 January 2026.
View on the app's Paper portfolio page (user, 2026-12-24). Test: studies/recheck/more_money*.py, parked_cash.py, data/tune/better-system/PLAN13.md.

  70%  Our picks + gap-ups + gold (gapfill.simulate, same rules as canslim/gapgold.py), started in cash on 1 January
  20%  Bitcoin while its last daily close (05:30 IST) is above its 100-day average, in rupees. Checked after every scan; bought or sold at the
       NEXT 05:30 close, 0.5% a trade. Otherwise this money waits in a liquid fund
  10%  liquid fund, the margin for gold futures worth 50% of the portfolio. Futures = GOLDBEES's daily move less 7% a year (what a
       future costs over gold itself), 0.05% a trade; their profit and loss goes in and out of this part every day
  reset to 70/20/10 + 50% after the first scan of a month, or when the margin falls under 10% of the gold position; counted at that
       evening's prices, 0.3% on what the stock part buys or sells
The stock system always buys what it picks, with new money if needed (gapfill.simulate, top_from); the mix holds the same stocks in the same
proportions, so it needs no new money itself. Liquid fund: 5% a year. Before tax. January to September uses lists worked out afterwards (thisyear.LISTS, GAPS), later days the stored scans;
everything up to BUILT was worked out on 24 Dec 2026. Rebuilt from scratch on every run, so a missed day fills itself in. Nothing is ever ordered.

usage: python -m canslim.newmix            fetch Bitcoin and rebuild
"""
import json
import urllib.request
from datetime import date, datetime, timedelta, timezone

import pandas as pd

from canslim import db, gapfill, thisyear
from canslim.cashfund import Fund
from canslim.data import ROOT
from canslim.momgold import GOLD_FILE
from canslim.paper import CAPITAL, COST, ohlc
from canslim.pickgold import gold_bars

BUILT = "2026-12-23"                                                    # last scan before this portfolio existed
SYS, BTC, MARGIN, GOLD = 0.70, 0.20, 0.10, 0.50
AVG, BTC_COST, FUT_COST, CARRY, LIQUID, LOW = 100, 0.005, 0.0005, 0.07, 0.05, 0.10
BTC_FILE = ROOT / "data" / "funds" / "BTC.parquet"                      # date (UTC day; it closes at 05:30 IST the next morning), usd, inr per dollar
GAPS = thisyear.LISTS.parent / "gaps_2026.parquet"                      # gap-ups before thisyear.LIVE
SCHEMA = """
CREATE TABLE IF NOT EXISTS newmix_equity(
  date TEXT PRIMARY KEY, equity REAL, system REAL, btc REAL, waiting REAL, margin REAL, gold_fut REAL, btc_price REAL, btc_avg REAL,
  btc_date TEXT, sys_equity REAL, sys_value REAL, sys_added REAL, sys_gold REAL, sys_cash REAL, n_pos INTEGER, n_gap INTEGER, market TEXT, nifty500 REAL, nifty50 REAL);
CREATE TABLE IF NOT EXISTS newmix_trades(
  symbol TEXT, kind TEXT, bought_as TEXT, signal_date TEXT, entry_date TEXT, entry REAL, shares REAL, invested REAL,
  exit_signal_date TEXT, exit_date TEXT, exit REAL, value REAL, pnl REAL, ret REAL, why TEXT, status TEXT);
CREATE TABLE IF NOT EXISTS newmix_moves(date TEXT, what TEXT, amount REAL, price REAL);
CREATE TABLE IF NOT EXISTS newmix_pending(signal_date TEXT, what TEXT);
"""


# ---------------------------------------------------------------- Bitcoin prices
def _yahoo(start: date) -> pd.DataFrame:
    import yfinance as yf
    x = yf.download(["BTC-USD", "INR=X"], start=start.isoformat(), progress=False, auto_adjust=False)["Close"]
    x.index = pd.DatetimeIndex(x.index).tz_localize(None).normalize()
    return pd.DataFrame({"usd": x["BTC-USD"], "inr": x["INR=X"]})


def _binance(start: date) -> pd.Series:
    t = int(datetime(start.year, start.month, start.day, tzinfo=timezone.utc).timestamp() * 1000)
    u = f"https://api.binance.com/api/v3/klines?symbol=BTCUSDT&interval=1d&limit=1000&startTime={t}"
    rows = json.load(urllib.request.urlopen(u, timeout=30))
    return pd.Series([float(r[4]) for r in rows], pd.to_datetime([r[0] for r in rows], unit="ms"))


def merge(old: pd.DataFrame, yahoo: pd.DataFrame, binance: pd.Series, today: pd.Timestamp) -> pd.DataFrame:
    """Adds finished UTC days after the stored ones. Yahoo first, Binance where Yahoo has no price or is over 3% away from it.
    Stops if a day is missing: a hole would shift the 100-day average."""
    first = old.index[-1] + pd.Timedelta(days=1) if len(old) else min([x.index[0] for x in (yahoo, binance) if len(x)])
    days = pd.date_range(first, today - pd.Timedelta(days=1))
    if not len(days):
        return old
    y = yahoo.usd.reindex(days) if len(yahoo) else pd.Series(index=days, dtype=float)
    b = binance.reindex(days) if len(binance) else pd.Series(index=days, dtype=float)
    usd = y.where(~((y / b - 1).abs() > .03)).fillna(b)
    rate = pd.concat([old.inr, yahoo.inr.dropna() if len(yahoo) else pd.Series(dtype=float)]) if len(old) else yahoo.inr.dropna()
    rate = rate[~rate.index.duplicated()].sort_index()
    rate = rate[(rate / rate.rolling(7, min_periods=1).median() - 1).abs() < .015]          # Yahoo prints a wrong rate now and then
    inr = rate.reindex(rate.index.union(days)).ffill().reindex(days)
    new = pd.DataFrame({"usd": usd, "inr": inr})
    if new.isna().any().any():
        raise RuntimeError(f"no price for {[str(d.date()) for d in new.index[new.isna().any(axis=1)]][:5]}")
    return pd.concat([old, new]) if len(old) else new


def update_btc() -> str:
    """Fetches what is missing since the last stored day. A stored day is never rewritten."""
    old = pd.read_parquet(BTC_FILE) if BTC_FILE.exists() else pd.DataFrame(columns=["usd", "inr"], dtype=float)
    start = old.index[-1].date() - timedelta(days=10) if len(old) else date(2025, 6, 2)
    got, errors = {}, []
    for name, f in (("yahoo", _yahoo), ("binance", _binance)):
        try:
            got[name] = f(start)
        except Exception as e:
            errors.append(f"{name}: {type(e).__name__} {e}")
    if not got:
        raise RuntimeError("; ".join(errors))
    new = merge(old, got.get("yahoo", pd.DataFrame(columns=["usd", "inr"], dtype=float)), got.get("binance", pd.Series(dtype=float)),
                pd.Timestamp(datetime.now(timezone.utc).date()))
    BTC_FILE.parent.mkdir(parents=True, exist_ok=True)
    new.rename_axis("date").to_parquet(BTC_FILE)
    return f"to {new.index[-1]:%Y-%m-%d}" + (f" ({'; '.join(errors)})" if errors else "")


# ---------------------------------------------------------------- the mix
def simulate(system: pd.Series, btc: pd.Series, gold: pd.Series, capital=CAPITAL, btc_cost=BTC_COST) -> dict:
    """system: value of the stock system per scan date. btc: rupee price per UTC day. gold: GOLDBEES close per day.
    Returns eq (a row per scan), moves, and pending (what to do before the next scan)."""
    avg = btc.rolling(AVG).mean()
    one = pd.Timedelta(days=1)
    at = lambda s, t: float(s.iloc[s.index.searchsorted(t, side="right") - 1])                # last value known at t
    eq, moves, prev = [], [], None
    for d in system.index:
        t = pd.Timestamp(d)
        if prev is None:
            a, b, w, m, g = SYS * capital, 0.0, BTC * capital, MARGIN * capital - GOLD * capital * FUT_COST, GOLD * capital
            moves.append((d, "start", capital, None))
        else:
            t0 = pd.Timestamp(prev)
            days = (t - t0).days
            a *= system[d] / system[prev]
            grow = (1 + LIQUID) ** (days / 365)
            m = m * grow
            p0, fill, p1 = at(btc, t0 - one), at(btc, t0), at(btc, t - one)                   # last evening, the next 05:30 close, this evening
            b *= fill / p0
            if want and w > 0:                                                               # out of the liquid fund into Bitcoin
                moves.append((f"{t0 + one:%Y-%m-%d}", "bought Bitcoin", w, fill))
                b, w = b + w * (1 - btc_cost), 0.0
            elif not want and b > 0:
                moves.append((f"{t0 + one:%Y-%m-%d}", "sold Bitcoin", b * (1 - btc_cost), fill))
                b, w = 0.0, w + b * (1 - btc_cost)
            b, w = b * p1 / fill, w * grow
            r = at(gold, t) / at(gold, t0) - 1
            m += g * (r - CARRY * days / 365)
            g *= 1 + r
        e = a + b + w + m
        if prev is not None and (d[:7] != prev[:7] or m < LOW * g):
            why = "monthly reset" if d[:7] != prev[:7] else "margin refilled"
            cost = COST * abs(SYS * e - a) + FUT_COST * abs(GOLD * e - g) + (btc_cost * abs(BTC * e - b - w) if b > 0 else 0)
            moves += [(d, f"{why}: stocks", SYS * e - a, None), (d, f"{why}: gold futures", GOLD * e - g, None)]
            e -= cost
            a, g, m = SYS * e, GOLD * e, MARGIN * e
            b, w = (BTC * e, 0.0) if b > 0 else (0.0, BTC * e)
        price, mean = at(btc, t - one), at(avg, t - one)
        want = price > mean
        eq.append({"date": d, "equity": e, "system": a, "btc": b, "waiting": w, "margin": m, "gold_fut": g, "btc_price": price, "btc_avg": mean,
                   "btc_date": f"{btc.index[btc.index.searchsorted(t - one, side='right') - 1]:%Y-%m-%d}"})
        prev = d
    pending = ["buy Bitcoin with " + f"{w:.0f}"] if want and w > 0 else ["sell the Bitcoin"] if not want and b > 0 else []
    return {"eq": eq, "moves": moves, "pending": pending}


def save_gaps() -> int:
    """The year's gap-ups before thisyear.LIVE, once, by the live rule (gapfill.signals), each taken as found on its own evening."""
    from canslim import data, factors
    P = data.panels()
    F = factors.price_factors(P)
    ix, fund = P["close"].index, data.fundamentals()
    S = gapfill.signals(P, factors.universe_mask(P, F), F["rs_ibd"], {s: f["q"]["known"] for s, f in fund.items() if "q" in f},
                        ix[(ix >= thisyear.START) & (ix < thisyear.LIVE)])
    S["industry"] = [fund[s].get("industry") for s in S.symbol]
    S.to_parquet(GAPS, index=False)
    return len(S)


def system(c, strong: set | None = None, may_hold: dict | None = None) -> tuple:
    """Our picks + gap-ups + gold, started in cash on 1 January: (result of gapfill.simulate, scan dates). strong, may_hold: see gapfill.simulate."""
    dates, market, snaps = thisyear.inputs(c)
    passing = {d: list(s[s.n_fail == 0].sort_values("sys_rank").index) for d, s in snaps.items()}
    passing = {d: passing[d] for d in dates}
    ind = {(s, d): g for d, x in snaps.items() for s, g in x.industry.items()}
    G = pd.read_parquet(GAPS)
    rows = list(G[G.date < thisyear.LIVE].sort_values(["date", "rs", "symbol"], ascending=[True, False, True])[["date", "symbol", "industry"]].itertuples(index=False))
    rows += c.execute("SELECT date, symbol, industry FROM gap_signals WHERE date>=? AND found=date ORDER BY date, rs DESC, symbol", (thisyear.LIVE,)).fetchall()
    gaps, own = {}, {}
    for d, s, g in rows:
        gaps.setdefault(d, []).append(s)
        own[s] = g
    r = gapfill.simulate(passing, market, lambda s, d: ind.get((s, d)) or own.get(s), gaps, fund=Fund(gold_bars(pd.read_parquet(GOLD_FILE))), strong=strong,
                         top_from=thisyear.START, may_hold=may_hold)
    return r, dates


def run(c=None) -> dict:
    own, c = c is None, c or db.connect()
    c.executescript(gapfill.SCHEMA + SCHEMA)
    db.add_columns(c, "newmix_equity", "sys_value", "sys_added")
    s, dates = system(c)
    S = pd.DataFrame(s["eq"]).set_index("date")
    B = pd.read_parquet(BTC_FILE)
    gold = gold_bars(pd.read_parquet(GOLD_FILE)).close
    grown = S.unit * CAPITAL                                             # what Rs 10 lakh in the stock system became, without the money added to it
    r = simulate(grown, B.usd * B.inr, gold)
    E = pd.DataFrame(r["eq"])
    E = E.assign(sys_equity=grown.values, sys_value=S.equity.values, sys_added=S.added.values, sys_gold=S.fund.values, sys_cash=S.cash.values, n_pos=S.n_pos.values, n_gap=S.n_gap.values, market=S.market.values)
    E = pd.concat([pd.DataFrame([{"date": thisyear.BASE, "equity": CAPITAL, "sys_equity": CAPITAL, "sys_value": CAPITAL, "sys_added": CAPITAL}]), E], ignore_index=True)
    for col, name in (("nifty500", "NIFTY500"), ("nifty50", "NIFTY50")):
        ix = thisyear.index_close(name)
        E[col] = [float(ix.loc[:pd.Timestamp(d)].iloc[-1]) for d in E.date]
    last = dates[-1]
    P = [f"buy {x} ({k})" for x, k in s["buy"]] + [f"sell {x} ({w})" for x, w in s["sell"].items()] + r["pending"]
    T = pd.DataFrame(s["trades"]).drop(columns=["nfail", "peak"], errors="ignore")
    for name, df in (("equity", E), ("trades", T), ("moves", pd.DataFrame(r["moves"], columns=["date", "what", "amount", "price"])),
                     ("pending", pd.DataFrame({"signal_date": last, "what": P}))):
        c.execute(f"DELETE FROM newmix_{name}")
        if len(df):
            df.to_sql(f"newmix_{name}", c, if_exists="append", index=False)
    c.commit()
    e = E.iloc[-1]
    if own:
        c.close()
    late = (pd.Timestamp(last) - pd.Timestamp(e.btc_date)).days - 1
    return {"as_of": last, "equity": round(e.equity), "since 1 Jan": f"{e.equity / CAPITAL - 1:+.1%}", "stocks": int(e.n_pos), "Bitcoin": "held" if e.btc > 0 else "waiting in the liquid fund",
            "Bitcoin price date": e.btc_date + (f" ({late} DAYS OLD)" if late > 0 else ""), "gold price date": f"{gold.index[-1]:%Y-%m-%d}", "to do": len(P)}


if __name__ == "__main__":
    print("Bitcoin prices", update_btc())
    print(run())
