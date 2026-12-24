"""How much of 2016-22 carried over into 2023-26, and where today's rules sit (description only, nothing is chosen here).
usage: python -m canslim.studies.grid.carry WORKDIR"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from canslim.studies.grid import engine as E
from canslim.studies.grid.sweep import KEYS, stats

if __name__ == "__main__":
    w, OUT = Path(sys.argv[1]), Path("data/tune/grid")
    E.init(w)
    T = pd.read_parquet(w / "grid.parquet")
    C = [E.BASE] + [c for kind in ("wide", "near") for f in sorted(w.glob(f"grid_{kind}_*.json")) for c in json.load(open(f))]
    d, G, o = T.iloc[0], T.iloc[1:], {}
    N = G[G.half == "near"]
    for n, X in (("wide", G[G.half == "wide"]), ("near", N)):
        o[n] = {"corr": X["r 16-22"].corr(X["r 23-26"]), "rank corr": X["r 16-22"].rank().corr(X["r 23-26"].rank()), "middle": X["r all"].median(), "middle fall": X["f all"].median(),
                "D beats % 16-22": (X["r 16-22"] < d["r 16-22"]).mean() * 100, "D beats % 23-26": (X["r 23-26"] < d["r 23-26"]).mean() * 100, "D beats % all": (X["r all"] < d["r all"]).mean() * 100,
                "middle 23-26": X["r 23-26"].median(), "beat nifty500 % all": (X["r all"] > 12.3).mean() * 100, "losing % all": (X["r all"] < 0).mean() * 100}
    q = G[(G["r 16-19"] > d["r 16-19"]) & (G["r 20-22"] > d["r 20-22"]) & (G["f 16-22"] >= d["f 16-22"] - 3)]
    o["qualified"] = {"n": len(q), "ahead of D in 23-26": int((q["r 23-26"] > d["r 23-26"]).sum()), "middle 16-22": q["r 16-22"].median(), "middle 23-26": q["r 23-26"].median(), "best 23-26": q["r 23-26"].max()}
    t = G.nlargest(100, "r 16-22")
    o["top100"] = {"16-22": t["r 16-22"].median(), "23-26": t["r 23-26"].median(), "beats % of grid 23-26": np.mean([(G["r 23-26"] < v).mean() for v in t["r 23-26"]]) * 100}
    o["all three and fall"] = int(((G["r 16-19"] > d["r 16-19"]) & (G["r 20-22"] > d["r 20-22"]) & (G["r 23-26"] > d["r 23-26"]) & (G["f all"] >= d["f all"] - 3)).sum())
    A = pd.read_csv(OUT / "average_effect.csv", keep_default_na=False)
    late = []
    for k in KEYS:
        s = pd.Series([str(C[i][k]) for i in N.index], index=N.index)
        m = N.groupby(s)["r 23-26"].mean()
        late += [(k, v, m[v] - m[str(E.BASE[k])]) for v in m.index]
    A = A.drop(columns=[c for c in A.columns if c == "lead 23-26"]).merge(pd.DataFrame(late, columns=["knob", "value", "lead 23-26"]), on=["knob", "value"], validate="one_to_one")
    A.to_csv(OUT / "average_effect.csv", index=False)
    B = A[A.D.astype(str) != "True"]
    both = B[(B["lead 16-19"] > 0) & (B["lead 20-22"] > 0)]
    o["knobs"] = {"tried": len(B), "helped in both halves": len(both), "of those, helped in 23-26": int((both["lead 23-26"] > 0).sum()), "corr of effects": B["lead"].corr(B["lead 23-26"])}
    json.dump(o, open(OUT / "carry.json", "w"), indent=1, default=float)
    print(json.dumps(o, indent=1, default=lambda x: round(float(x), 2)))
    print(both.sort_values("lead", ascending=False)[["knob", "value", "lead 16-19", "lead 20-22", "lead 23-26", "n"]].round(1).to_string(index=False))
    bad = B[(B["lead 16-19"] < 0) & (B["lead 20-22"] < 0)]
    print("worst:"), print(bad.sort_values("lead").head(14)[["knob", "value", "lead 16-19", "lead 20-22", "lead 23-26"]].round(1).to_string(index=False))
    x = {}
    for n, dr in (("no CUPID", ["CUPID"]), ("no 1 best", ["CUPID"]), ("no 5 best", ["CUPID", "KPIGREEN", "MAZDOCK", "BSE", "APARINDS"])):
        x[n] = {k: round(float(v), 1) for k, v in stats(E.run(drop=[E.W["syms"].index(s) for s in dr]), E.W["idx"]).items() if k in ("all", "23-26")} if E.W else None
    print(x)
