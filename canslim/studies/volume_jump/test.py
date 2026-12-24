"""Volume jumps, see data/tune/volume-jump/PLAN.md.   usage: python -m canslim.studies.volume_jump.test"""
import numpy as np
import pandas as pd

from canslim import data, factors, movers
from canslim.picktrack import N500, index_px


def main():
    P = data.panels()
    U = factors.universe_mask(P, factors.price_factors(P))
    first, _ = movers.jumps(P, U)
    ma = P["close"].rolling(200, min_periods=180).mean()
    up = (P["close"] > ma) & (ma > ma.shift(21)) & U.reindex(index=ma.index, columns=ma.columns).fillna(False).astype(bool)
    c, o = P["close"].ffill(limit=10), P["open"]
    n = index_px(N500).close.reindex(c.index).ffill()
    near = c >= .85 * P["high"].rolling(252, min_periods=200).max()
    buy, nb = o.shift(-1), n                                                   # index from the signal close
    ex = {k: (c.shift(-k) / buy - 1).sub(n.shift(-k) / nb - 1, axis=0) for k in (21, 63, 126)}
    peak = c[::-1].rolling(126, min_periods=126).max()[::-1].shift(-1) / buy - 1
    day_any = first.any(axis=1)
    rows = []
    for a, b in (("2016", "2019"), ("2020", "2022"), ("2023", "2026")):
        for name, m in (("jump", first), ("jump, near high", first & near), ("jump, not near high", first & ~near),
                        ("uptrend stocks, same days", up.where(day_any, False) & ~first)):
            m = m.loc[a:b]
            r = {"years": f"{a}-{b}", "group": name, "n": int(m.values.sum())}
            for k, lab in ((21, "1m"), (63, "3m"), (126, "6m")):
                x = ex[k].loc[a:b].values[m.values]
                x = x[np.isfinite(x)]
                r[f"{lab} median"], r[f"{lab} mean"] = np.median(x) * 100, x.mean() * 100
            x = peak.loc[a:b].values[m.values]
            r["50%+ in 6m"] = (x[np.isfinite(x)] >= .5).mean() * 100
            rows.append(r)
    T = pd.DataFrame(rows).round(1)
    pd.set_option("display.width", 200, "display.max_columns", 20)
    print(T.to_string(index=False))
    T.to_csv("data/tune/volume-jump/results.csv", index=False)
    print("a day, last 60 sessions:", round(first.iloc[-60:].sum(axis=1).mean(), 1))
    for d in c.index[-5:]:
        print(d.date(), first.columns[first.loc[d]].tolist())
    z = first["AZAD"]
    print("AZAD", [f"{d:%Y-%m-%d}" for d in z.index[z]])


if __name__ == "__main__":
    main()
