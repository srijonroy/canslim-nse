"""E1 (PLAN11.md): do results jumps where buyers keep the shares do better?
usage: python events.py prepare PXDIR OUT.pkl      python events.py test OUT.pkl"""
import pickle
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "recheck"))
H = (21, 63, 126)
ERAS = (("2012-15 (never used)", "2012", "2015"), ("2016-22", "2016", "2022"), ("2023-26", "2023", "2026"))


def prepare(px, out):
    from rebuild import prices
    W, info = prices(px, 2011)
    C, days = W["close"], W["close"].index
    names = W["names"]                                                   # symbol of the time -> newest symbol
    d = pd.concat([pd.read_parquet(f"data/delivery/{y}.parquet") for y in range(2011, 2027)])
    d["sym"] = d.sym.str.replace("&", "and").map(names)
    d["kept"] = (d.deliv / d.traded).clip(0, 1)
    K = d.dropna(subset=["sym"]).drop_duplicates(["date", "sym"], keep="last").pivot(index="date", columns="sym", values="kept").reindex(index=days, columns=C.columns)
    V = W["volume"]
    Q = K * V                                                            # delivered shares, split-adjusted
    med = (C * V).rolling(50, min_periods=40).median()
    liq = (C >= 20) & (med >= 3e7) & (C.notna().rolling(252, min_periods=1).sum() >= 200)
    x1 = Q / Q.rolling(50, min_periods=35).mean().shift(1)
    x10 = Q.rolling(10, min_periods=8).mean() / Q.rolling(50, min_periods=35).mean()
    pc, vx = C.shift(1), V / V.rolling(50, min_periods=40).mean().shift(1)
    J = ((W["open"] >= 1.03 * pc) & (C >= 1.07 * pc) & (vx >= 3) & liq).values
    F = pd.read_parquet("data/events/result_filings.parquet")
    F = F[F.kind.isin(["result", "bse"])]
    F["j"] = F.sym.map(names).map({s: j for j, s in enumerate(C.columns)})
    F = F.dropna(subset=["j"])
    rows = set()
    for j, p in zip(F.j.astype(int), days.searchsorted(F.eff.values)):
        for i in (p, p + 1):
            if i < len(days) and J[i, j]:
                rows.add((i, j))
                break
    pickle.dump(dict(days=days, syms=list(C.columns), O=W["open"].values, C=C.ffill().values, med=med.values, liq=liq.values, x1=x1.values, x10=x10.values, kept=K.values, vx=vx.values, day=(C / pc - 1).values,
                     events=sorted(rows)), open(out, "wb"), protocol=4)
    print("days", len(days), "stocks", C.shape[1], "delivery known", f"{K.notna().values[liq.values].mean():.1%}", "events", len(rows))


def prepare_old(px, out):
    """Addendum: 2006-15, no results dates, so jumps inside the four results seasons among the 500 most traded stocks."""
    from rebuild import prices
    W, info = prices(px, 2005, 2016)
    W = {k: (v if k == "names" else v[:"2016-07-15"].dropna(axis=1, how="all")) for k, v in W.items()}
    C, V = W["close"], W["volume"]
    days = C.index
    d = pd.concat([pd.read_parquet(f"data/delivery/{y}.parquet") for y in range(2006, 2017)])
    d["sym"] = d.sym.str.replace("&", "and").map(W["names"])
    K = (d.assign(k=(d.deliv / d.traded).clip(0, 1)).dropna(subset=["sym"]).drop_duplicates(["date", "sym"], keep="last").pivot(index="date", columns="sym", values="k").reindex(index=days, columns=C.columns))
    med = W["value"].rolling(50, min_periods=40).median()
    liq = (med.rank(axis=1, ascending=False) <= 500) & (W["raw"] >= 20) & (C.notna().rolling(252, min_periods=1).sum() >= 200)
    pc, vx = C.shift(1), V / V.rolling(50, min_periods=40).mean().shift(1)
    md = days.month * 100 + days.day
    season = np.zeros(len(days), bool)
    for a, b in ((110, 215), (410, 531), (710, 815), (1010, 1115)):
        season |= (md >= a) & (md <= b)
    J = ((W["open"] >= 1.03 * pc) & (C >= 1.07 * pc) & (vx >= 3) & liq).values & season[:, None] & ((days >= "2006-02-01") & (days <= "2015-12-31"))[:, None]
    ev = list(zip(*map(lambda z: z.tolist(), np.nonzero(J))))
    pickle.dump(dict(days=days, O=W["open"].values, C=C.ffill().values, med=med.values, liq=liq.values, kept=K.values, events=ev), open(out, "wb"), protocol=4)
    print("days", len(days), days[0].date(), "stocks", C.shape[1], "jumps", len(ev), "delivery known", f"{K.notna().values[liq.values].mean():.1%}")


def test_old(f):
    D = pickle.load(open(f, "rb"))
    report(table(D, D["events"], D["kept"]), "ADDENDUM: share of the jump day's volume that was kept, results seasons",
           (("2006-10", "2006", "2010"), ("2011-15", "2011", "2015"), ("2006-15", "2006", "2015")))


def excess(D, ev):
    """Return from the next open to the close h sessions later, minus the median liquid stock of the same size (5 groups by traded value)."""
    out = {}
    for i in sorted({i for i, _ in ev}):
        if i + 1 >= len(D["days"]):
            continue
        L = np.flatnonzero(D["liq"][i])
        grp = pd.qcut(pd.Series(D["med"][i, L]).rank(method="first"), 5, labels=False).values
        g = dict(zip(L, grp))
        for h in H:
            k = i + h
            if k >= len(D["days"]):
                continue
            r = D["C"][k] / D["O"][i + 1] - 1
            base = [np.nanmedian(r[L[grp == q]]) for q in range(5)]
            for a, j in ev:
                if a == i and j in g:
                    out[(i, j, h)] = r[j] - base[g[j]]
    return out


def table(D, ev, x):
    ex = excess(D, ev)
    T = pd.DataFrame([{"i": i, "j": j, "x": x[i, j], **{h: ex.get((i, j, h), np.nan) for h in H}} for i, j in ev]).dropna(subset=["x"])
    T["d"] = D["days"][T.i]
    T["third"] = T.groupby(T.d.dt.year).x.transform(lambda z: pd.qcut(z.rank(method="first"), 3, labels=False) if len(z) >= 6 else np.nan)
    return T


def report(T, title, eras=ERAS + (("all years", "2012", "2026"),)):
    print("\n" + title, len(T), "events")
    for name, a, b in eras:
        t = T[(T.d >= a) & (T.d <= b + "-12-31")]
        if len(t) < 20:
            continue
        s = f"  {name:22s} n={len(t):4d}"
        for h in H:
            y = t[["third", "d", h]].dropna()
            y = y.assign(v=y[h].clip(-1, 2))
            m = y.groupby("third").v.mean() * 100
            med = y.groupby("third").v.median() * 100
            q = y.groupby([y.d.dt.to_period("Q"), "third"]).v.agg(["mean", "size"]).unstack()
            ok = (q["size"].get(2.0, 0) >= 3) & (q["size"].get(0.0, 0) >= 3)
            dq = (q["mean"][2.0] - q["mean"][0.0])[ok]
            t_ = dq.mean() / dq.std() * len(dq) ** .5 if len(dq) > 3 else np.nan
            s += f" | {h:3d}: low {m.get(0, np.nan):5.1f} mid {m.get(1, np.nan):5.1f} high {m.get(2, np.nan):5.1f} (median {med.get(0, np.nan):5.1f} / {med.get(2, np.nan):5.1f}) diff {m.get(2, np.nan) - m.get(0, np.nan):5.1f} t {t_:4.1f}"
        print(s)


def test(f):
    D = pickle.load(open(f, "rb"))
    ev = [(i, j) for i, j in D["events"] if D["days"][i] >= pd.Timestamp("2012-01-10")]
    T = table(D, ev, D["x1"])
    print("share kept on jump days: median", f"{np.nanmedian([D['kept'][i, j] for i, j in ev]):.0%}", "| usual day", f"{np.nanmedian(D['kept'][D['liq']]):.0%}", "| X by third", T.groupby("third").x.median().round(1).to_dict(),
          "| X against volume multiple, rank corr.", round(T.x.corr(pd.Series([D["vx"][i, j] for i, j in zip(T.i, T.j)], index=T.index), method="spearman"), 2))
    report(T, "E1 main: delivered shares on the jump day / usual")
    report(table(D, ev, D["kept"]), "side view (not the decision): share of the day's volume that was kept")
    T.to_pickle(f.replace(".pkl", "_x1.pkl"))


if __name__ == "__main__":
    {"prepare": prepare, "test": test, "prepare_old": prepare_old, "test_old": test_old}[sys.argv[1]](*sys.argv[2:])
