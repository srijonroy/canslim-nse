"""One clean table of US stocks: Alpaca's list + the missing companies, own split adjustment. usage: python -m canslim.studies.us.build_us want|build WORKDIR
want: which of the missing companies were ever big enough (their split-adjusted prices are fetched next)."""
import re
import sys

import numpy as np
import pandas as pd

STAGE, W = sys.argv[1], sys.argv[2]
FUND = re.compile(r"\b(2x|1\.5x|1\.75x|3x|-1x|ultrapro|ultrashort|inverse|direxion|proshares|graniteshares|t-rex|tradr|defiance|leverage shares|etf|etn|etns|fund|index|ishares|spdr|vaneck|velocityshares|ipath|yieldmax|roundhill|futures|bitcoin trust|ether(eum)? trust|gold trust|silver trust|grayscale)\b", re.I)
Z = np.load(f"{W}/us.npz")
days, syms = pd.DatetimeIndex(Z["days"]), Z["syms"]


def missing():
    """Rows of the extra tickers that are not already in our tables under another name, cut into separate companies at holes of over 15 days."""
    x = pd.read_parquet(f"{W}/us_extra_raw.parquet")
    x["t"] = pd.to_datetime(x.t.str[:10])
    x["i"] = days.get_indexer(x.t)
    x = x[(x.i >= 0) & (x.v > 0)].drop_duplicates(["sym", "i"])                           # zero volume = Alpaca filling days after a ticker stopped trading
    RC, RV = Z["RC"], Z["RV"]
    i, j = np.where(np.isfinite(RC))
    known = pd.MultiIndex.from_arrays([i, np.round(RC[i, j], 3).astype("float32"), np.round(RV[i, j] / 100).astype("int64")])
    key = pd.MultiIndex.from_arrays([x.i, np.round(x.c.astype("float32"), 3).astype("float32"), np.round(x.v.astype("float32") / 100).astype("int64")])
    dup = key.isin(known)
    x = x[~dup].sort_values(["sym", "i"])
    # the same company under two of the extra tickers (renamed, then delisted): keep the first
    x = x[~x.duplicated(["i", "c", "v"]) | (x.v < 1000)]
    x["part"] = (x.groupby("sym").i.diff() > 15).groupby(x.sym).cumsum()
    x["id"] = x.sym + "~" + x.part.astype(str)
    n = x.groupby("id").i.transform("size")
    return x[n >= 60], int(dup.sum())


if STAGE == "want":
    x, dup = missing()
    x["money"] = x.c * x.v
    med = x.groupby("id").money.rolling(50, min_periods=40).median().reset_index(level=0, drop=True)
    big = x[med.reindex(x.index) >= 20e6]
    g = big.groupby("id").agg(sym=("sym", "first"), days=("i", "size"))
    life = x[x.id.isin(g.index)].groupby("id").agg(a=("t", "min"), b=("t", "max"), last=("c", "last"))
    g = g.join(life)
    name = pd.read_parquet("data/daytrade/alpaca/assets.parquet").drop_duplicates("symbol").set_index("symbol").name.reindex(g.sym).fillna("").values
    g["name"] = name
    g.to_parquet(f"{W}/us_want.parquet")
    open(f"{W}/us_want.txt", "w").write("\n".join(sorted(set(g.sym))))
    print("rows already known under another ticker", dup, "| missing companies that traded $20m+ a day at some time:", len(g))
    print("ended by year", g.b.dt.year.value_counts().sort_index().to_dict())
    print("\n".join(" ".join(f"{r.sym}:{r.a:%y%m}-{r.b:%y%m}" for r in g.iloc[k:k + 14].itertuples()) for k in range(0, len(g), 14)))


def adjust(raw, adj):
    """Adjusted closes from our own daily moves: where raw and split-adjusted moves differ, the smaller one is the real one
    (a true split makes the raw price jump; a spin-off booked as a split makes the adjusted one jump). Returns prices and the days corrected."""
    r = pd.DataFrame(raw).ffill().values
    a = pd.DataFrame(adj).ffill().values
    lr, la = np.log(r[1:] / r[:-1]), np.log(a[1:] / a[:-1])
    use = np.where(np.abs(lr - la) < .004, la, np.where(np.abs(lr) < np.abs(la), lr, la))
    wrong = (np.abs(lr - la) >= .004) & (np.abs(lr) < np.abs(la)) & (np.abs(la) > .15)
    use = np.nan_to_num(use)
    lvl = np.vstack([np.zeros(r.shape[1]), np.cumsum(use, 0)])
    last = lvl[-1]
    return np.exp(lvl - last) * r[-1], wrong                                              # ends at the last real price


if STAGE == "build":
    import pickle
    sys.path.insert(0, "canslim/studies/recheck")
    from rebuild import market
    x, _ = missing()
    want = pd.read_parquet(f"{W}/us_want.parquet")
    x = x[x.id.isin(want.index)]
    s = pd.read_parquet(f"{W}/us_extra_split.parquet")
    s["i"] = days.get_indexer(pd.to_datetime(s.t.str[:10]))
    x = x.merge(s[["sym", "i", "c"]].drop_duplicates(["sym", "i"]).rename(columns={"c": "ac"}), on=["sym", "i"], how="left")
    ids = np.array(sorted(x.id.unique()))
    jj = pd.Index(ids).get_indexer(x.id)
    E = {}
    for k, col in (("o", "o"), ("c", "c"), ("v", "v"), ("a", "ac")):
        m = np.full((len(days), len(ids)), np.nan)
        m[x.i, jj] = x[col].values
        E[k] = m
    RC, RV, C, O = (Z[k].astype(float) for k in ("RC", "RV", "C", "O"))
    med = pd.DataFrame(RC * RV).rolling(50, min_periods=40).median().values
    keep = (np.nan_to_num(med) >= 10e6).any(0)
    name = pd.read_parquet("data/daytrade/alpaca/assets.parquet").drop_duplicates("symbol").set_index("symbol").name
    nm = name.reindex(syms).fillna("").values
    fund = np.array([bool(FUND.search(n)) for n in nm])
    print("in our list but funds by name:", int((keep & fund).sum()), [f"{a}={b[:38]}" for a, b in zip(syms[keep & fund], nm[keep & fund])][:400:12])
    drop = set(open(f"{W}/us_funds.txt").read().split())                                  # dead funds among the missing tickers, marked by hand
    k2 = np.array([i not in drop for i in ids])
    keep &= ~fund
    ro = Z["O"].astype(float) * RC / C                                                    # raw open
    raw, vol, op, ad = (np.hstack([a[:, keep], b[:, k2]]) for a, b in ((RC, E["c"]), (RV, E["v"]), (ro, E["o"]), (C, E["a"])))
    name_ = np.r_[syms[keep], ids[k2]]
    ad = np.where(np.isfinite(ad), ad, raw)                                               # adjust() takes the raw move where the two levels do not join
    # zero volume = filled in after a ticker stopped trading
    raw = np.where(vol > 0, raw, np.nan)
    traded = np.isfinite(raw)
    P, wrong = adjust(raw, ad)
    print("wrong splits put right:", int(wrong.sum()), [(name_[j], str(days[i + 1].date())) for i, j in np.argwhere(wrong)][:12])
    full = pd.read_parquet(f"{W}/us_full.parquet")                                         # big falls that were a dividend or a spin-off (the holder got the value): Alpaca's full adjustment
    nj = {s: j for j, s in enumerate(name_)}
    for z in full[(full.full - full.ours) > .05].itertuples():
        i, j = days.get_loc(pd.Timestamp(z.day)), nj[z.s]
        P[:i, j] *= (P[i, j] / P[i - 1, j]) / (1 + z.full)
    o = P * op / pd.DataFrame(raw).ffill().values
    first = traded.argmax(0)
    last = len(days) - 1 - traded[::-1].argmax(0)
    money = raw * vol
    v_adj = money / P
    end = []
    for j in np.where(last < len(days) - 6)[0]:                                           # stopped trading
        i = last[j]
        fell = P[i, j] / P[max(first[j], i - 60), j] - 1
        f = 0.0 if fell < -.30 and (raw[i, j] < 5 or name_[j] in ("SIVB~0", "SBNY")) else 1.0
        end.append((name_[j], str(days[i].date()), round(float(fell), 2), f))
        P[i + 1:, j] = P[i, j] * f + 1e-9
        o[i + 1:min(i + 11, len(days)), j] = P[i, j] * f + 1e-9
    P[np.arange(len(days))[:, None] < first[None]] = np.nan
    e = pd.DataFrame(end, columns=["s", "end", "fell60", "worth"])
    print("stopped trading:", len(e), "| treated as worthless:", int((e.worth == 0).sum()), e[e.worth == 0].s.tolist()[:60])
    df = lambda a: pd.DataFrame(a, days)
    Cn = df(np.where(traded, P, np.nan))
    m = {n: Cn.rolling(n, min_periods=int(n * .9)).mean() for n in (50, 150, 200)}
    trend = (Cn > m[50]) & (m[50] > m[150]) & (m[150] > m[200]) & (m[200] > m[200].shift(21))
    high = Cn >= .85 * Cn.rolling(252, min_periods=200).max()                             # closing highs (day highs are not in the table)
    q = lambda a, b: Cn.shift(a) / Cn.shift(b) - 1
    rs = .4 * q(0, 63) + .2 * q(63, 126) + .2 * q(126, 189) + .2 * q(189, 252)
    medm = df(money).rolling(50, min_periods=40).median()
    liq = (df(raw) >= 10) & (medm >= 20e6) & (df(traded).rolling(252, min_periods=1).sum() >= 200)
    rank = rs.where(liq).rank(axis=1, pct=True)
    ok = (liq & trend & high & (rank >= .8)).values
    rk = rank.values
    passing = [sorted(np.flatnonzero(ok[i]), key=lambda j: -rk[i, j]) for i in range(len(days))]
    pc = Cn.shift(1)
    vx = df(v_adj) / df(v_adj).rolling(50, min_periods=40).mean().shift(1)
    J = ((df(o) >= 1.03 * pc) & (Cn >= 1.07 * pc) & (vx >= 3) & liq).values
    gaps = {i: sorted(np.flatnonzero(J[i]), key=lambda j: -np.nan_to_num(rk[i, j], nan=-1)) for i in range(len(days)) if J[i].any()}
    sp = pd.read_parquet(f"{W}/mkt/GSPC.parquet").close.reindex(days).ffill()
    total = pd.Series(np.nansum(np.where(np.isfinite(RC), RC * RV, 0), 1), days)
    up = market(sp, total)
    D = dict(days=days, syms=list(name_), O=np.where(np.isfinite(o), o, np.nan), C=P, traded=traded, passing=passing, gaps=gaps, up=up.values.astype(bool), liq=liq.values, ind=[-1] * len(name_), gold=np.ones((len(days), 2)), rk=rk.astype("float32"), med=medm.values.astype("float32"),
             raw=raw.astype("float32"), sp=sp.values)
    pickle.dump(D, open(f"{W}/us.pkl", "wb"), protocol=4)
    a = days.searchsorted(pd.Timestamp("2017-01-03"))
    r = P[1:] / P[:-1] - 1
    b = np.argwhere(liq.values[:-1] & traded[1:] & ((r > 1) | (r < -.5)))
    print("left after the fix, big moves in liquid stocks (over +100% or -50%):", len(b), [(name_[j], str(days[i + 1].date()), f"{r[i, j]:+.0%}") for i, j in b if r[i, j] < 0])
    print("stocks", len(name_), "| passing a day", round(np.mean([len(p) for p in passing[a:]]), 1), "| uptrend", round(up[a:].mean(), 2), "| gap-ups", sum(len(g) for i, g in gaps.items() if i >= a), "| liquid at the end", int(liq.values[-1].sum()))
