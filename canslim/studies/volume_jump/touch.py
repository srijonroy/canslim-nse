"""200-day touch, then a volume jump: data/tune/volume-jump/PLAN2.md.   usage: python -m canslim.studies.volume_jump.touch"""
import numpy as np
import pandas as pd

from canslim import data, factors, movers
from canslim.ma200 import AWAY, BAND, LOOK_FROM, LOOK_TO, lines
from canslim.picktrack import N500, index_px

WINDOW = 40


def main():
    P = data.panels()
    U = factors.universe_mask(P, factors.price_factors(P)).reindex_like(P["close"]).fillna(False).astype(bool)
    c, h, lo = P["close"], P["high"], P["low"]
    sma, ema = lines(c)
    rising = sma > sma.shift(20)
    hit = (((lo <= sma * (1 + BAND)) & (h >= sma * (1 - BAND))) | ((lo <= ema * (1 + BAND)) & (h >= ema * (1 - BAND)))) & rising & U
    was_above = (c / sma).shift(LOOK_TO).rolling(LOOK_FROM - LOOK_TO, min_periods=20).min() > 1 + AWAY
    pull = hit & was_above
    jump, _ = movers.jumps(P, U)
    recent = pull.astype(float).shift(1).rolling(WINDOW, min_periods=1).sum() > 0
    combo, rest = jump & recent, jump & ~recent
    first_touch = pull & ~(pull.astype(float).shift(1).rolling(20, min_periods=1).sum() > 0)
    up = (c > sma) & (sma > sma.shift(21)) & U & ~jump
    f, n = c.ffill(limit=10), index_px(N500).close.reindex(c.index).ffill()
    buy = P["open"].shift(-1)
    ex = {k: (f.shift(-k) / buy - 1).sub(n.shift(-k) / n - 1, axis=0) for k in (21, 63, 126)}
    peak = f[::-1].rolling(126, min_periods=126).max()[::-1].shift(-1) / buy - 1
    rows = []
    for a, b in (("2016", "2019"), ("2020", "2022"), ("2023", "2026")):
        for name, m in (("touch, then jump", combo), ("jump, no touch", rest), ("touch alone", first_touch),
                        ("other rising stocks, same days", up.where(combo.any(axis=1), False))):
            v = m.loc[a:b].values
            r = {"years": f"{a}-{b}", "group": name, "n": int(v.sum())}
            for k, lab in ((21, "1m"), (63, "3m"), (126, "6m")):
                x = ex[k].loc[a:b].values[v]
                x = x[np.isfinite(x)]
                r[f"{lab} median"], r[f"{lab} mean"] = np.median(x) * 100, x.mean() * 100
            x = peak.loc[a:b].values[v]
            r["50%+ in 6m"] = (x[np.isfinite(x)] >= .5).mean() * 100
            rows.append(r)
    T = pd.DataFrame(rows).round(1)
    pd.set_option("display.width", 200, "display.max_columns", 20)
    print(T.to_string(index=False))
    T.to_csv("data/tune/volume-jump/results_touch.csv", index=False)
    print("AZAD:", [f"{d:%Y-%m-%d}" for d in c.index[combo["AZAD"]]], "| last 20 sessions:",
          [(f"{d:%d %b}", s) for d in c.index[-20:] for s in c.columns[combo.loc[d]]])


if __name__ == "__main__":
    main()
