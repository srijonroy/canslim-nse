"""On the move: stocks that started beating the market weeks ago and are still at it. Worth a look, NOT picks.

(User, 2026-12-20. Plan and test: data/tune/movers/PLAN.md, studies/movers/test.py.) Prices only, every liquid stock.
  run         starts on the first close above the 50-day average while the stock's line against the Nifty 500 is above its own
              50-day average; ends after 5 closes in a row below the 50-day average
  on the move in a run for 15 to 250 sessions, both still true, 50-day average rising, up 10%+ more than the Nifty 500 since the start
"""
import numpy as np
import pandas as pd

MIN_AGE, MAX_AGE, MIN_GAIN, OUT_AFTER = 15, 250, 0.10, 5


def runs(close: pd.DataFrame, index: pd.Series) -> dict:
    """Day x stock frames from data up to each day only: age (sessions in the run, 0 = none), start (row of its first day),
    gain and rel (rise since the start, alone and against the index), ext (above the 50-day average), on."""
    c = close.ffill(limit=10)
    ma = c.rolling(50, min_periods=45).mean()
    line = c.div(index.reindex(c.index).ffill(), axis=0)
    good = ((c > ma) & (line > line.rolling(50, min_periods=45).mean())).values
    below, rising = ~(c >= ma).values, (ma > ma.shift(10)).values           # no price counts as below
    C, L = c.values, line.values
    T, N = C.shape
    start, nb = np.full(N, -1), np.zeros(N, int)
    S = np.full((T, N), -1, dtype=np.int32)
    for t in range(T):
        nb = np.where(below[t], nb + 1, 0)
        start[(start >= 0) & (nb >= OUT_AFTER)] = -1
        start[(start < 0) & good[t]] = t
        S[t] = start
    row, col = np.arange(T)[:, None], np.arange(N)[None, :]
    s = np.where(S >= 0, S, 0)
    none = S < 0
    gain, rel = (np.where(none, np.nan, x / x[s, col] - 1) for x in (C, L))
    age = np.where(none, 0, row - s + 1)
    f = lambda x: pd.DataFrame(x, index=c.index, columns=c.columns)
    on = good & rising & (age >= MIN_AGE) & (age <= MAX_AGE) & (np.nan_to_num(rel, nan=-1) >= MIN_GAIN)
    return {"age": f(age), "start": f(S), "gain": f(gain), "rel": f(rel), "ext": c / ma - 1, "on": f(on)}


SCHEMA = """
CREATE TABLE IF NOT EXISTS movers(
  date TEXT, rank INTEGER, symbol TEXT, industry TEXT, close REAL, start TEXT, first_on TEXT, age INTEGER, gain REAL, rel REAL,
  ext REAL, value_x REAL, is_new INTEGER, PRIMARY KEY(date, symbol));
CREATE TABLE IF NOT EXISTS jumps(
  date TEXT, symbol TEXT, industry TEXT, close REAL, day_gain REAL, volume_x REAL, from_high REAL, PRIMARY KEY(date, symbol));
"""
NEW_DAYS, LOOK_BACK = 5, 500
JUMP_GAIN, JUMP_VOLUME, JUMP_QUIET = 0.05, 3, 20


def jumps(P: dict, U: pd.DataFrame) -> tuple:
    """Volume jumps (user, 2026-12-22, after Azad Engineering): up 5%+ on 3x+ the 50-day average volume, above a rising 200-day
    average, first time in 20 sessions. A lookout: as a buying rule it failed (studies/volume_jump).
    Returns (day x stock: a jump, day x stock: volume multiple)."""
    c, v = P["close"], P["volume"]
    ma, vx = c.rolling(200, min_periods=180).mean(), v / v.rolling(50, min_periods=40).mean().shift(1)
    up = (c > ma) & (ma > ma.shift(21)) & U.reindex(index=c.index, columns=c.columns).fillna(False).astype(bool)
    hit = up & (c.pct_change(fill_method=None) >= JUMP_GAIN) & (vx >= JUMP_VOLUME)
    return hit & ~(hit.astype(float).shift(1).rolling(JUMP_QUIET, min_periods=1).sum() > 0), vx


def store_jumps(c, P: dict, U: pd.DataFrame, industry: dict) -> int:
    """Rebuilds the table for every session since the first scan."""
    since = c.execute("SELECT MIN(date) FROM snapshot").fetchone()[0]
    J, vx = jumps(P, U)
    g, hi = P["close"].pct_change(fill_method=None), P["high"].rolling(252, min_periods=200).max()
    rows = [(f"{d:%Y-%m-%d}", s, industry.get(s), float(P["close"].at[d, s]), float(g.at[d, s]), float(vx.at[d, s]),
             float(P["close"].at[d, s] / hi.at[d, s] - 1)) for d in J.index[J.index >= since] for s in J.columns[J.loc[d]]]
    c.execute("DELETE FROM jumps")
    c.executemany("INSERT INTO jumps VALUES(?,?,?,?,?,?,?)", rows)
    return len(rows)


def lists(P: dict, U: pd.DataFrame, index: pd.Series, days, industry: dict) -> pd.DataFrame:
    """Everything on the move on each of `days`, biggest rise against the index first."""
    days = pd.DatetimeIndex(days)
    ix = P["close"].index
    cut = max(ix.searchsorted(days.min()) - LOOK_BACK, 0)                    # a run older than that is off the list anyway
    c = P["close"].iloc[cut:]
    R, u = runs(c, index), U.reindex(index=c.index, columns=c.columns).fillna(False).astype(bool)
    val = (c * P["volume"].iloc[cut:]).fillna(0)
    a50 = val.rolling(50).mean()
    vx = a50 / a50.shift(50).rolling(150, min_periods=100).mean()
    on, out = (R["on"] & u).values, []
    for d in days:
        t = c.index.get_loc(d)
        rows = []
        for j in np.flatnonzero(on[t]):
            s, sym = int(R["start"].values[t, j]), c.columns[j]
            first = s + int(np.flatnonzero(on[s:t + 1, j])[0])
            rows.append((sym, industry.get(sym), c.values[t, j], f"{c.index[s]:%Y-%m-%d}", f"{c.index[first]:%Y-%m-%d}", t - s + 1,
                         R["gain"].values[t, j], R["rel"].values[t, j], R["ext"].values[t, j], vx.values[t, j], int(t - first < NEW_DAYS)))
        x = pd.DataFrame(rows, columns=["symbol", "industry", "close", "start", "first_on", "age", "gain", "rel", "ext", "value_x", "is_new"])
        x = x.sort_values("rel", ascending=False, kind="stable").reset_index(drop=True)
        x.insert(0, "rank", range(1, len(x) + 1))
        x.insert(0, "date", f"{d:%Y-%m-%d}")
        out.append(x)
    return pd.concat(out, ignore_index=True)


def run(c, P: dict, U: pd.DataFrame, industry: dict) -> dict:
    """Store the list of every scan that has none yet, so a missed evening fills itself."""
    from canslim.picktrack import N500, index_px
    c.executescript(SCHEMA)
    scans = [r[0] for r in c.execute("SELECT DISTINCT date FROM snapshot ORDER BY date")]
    have = {r[0] for r in c.execute("SELECT DISTINCT date FROM movers")}
    todo = [d for d in scans if (d not in have or d == scans[-1]) and pd.Timestamp(d) in P["close"].index]
    x = lists(P, U, index_px(N500).close, todo, industry)
    c.executemany("DELETE FROM movers WHERE date=?", [(d,) for d in todo])
    x.to_sql("movers", c, if_exists="append", index=False)
    nj = store_jumps(c, P, U, industry)
    c.commit()
    z = x[x.date == todo[-1]]
    return {"as_of": todo[-1], "on the move": len(z), "new in the last 5 sessions": int(z.is_new.sum()), "scans filled": len(todo), "volume jumps stored": nj}
