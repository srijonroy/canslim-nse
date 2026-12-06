import sys, numpy as np
sys.path.insert(0, r"C:/Project/asd/canslim/studies")
import stress_tax as A
lab, ctx = A.lab, A.ctx
full = lab.run(ctx.score, ctx.cfg(), period=("2016-01-01", None))
by = full.trades.assign(lr=np.log1p(full.trades.ret)).groupby("sym").lr.sum().sort_values(ascending=False)
base = ctx.score
for k in (3, 5):
    sc = base.copy(); sc[list(by.index[:k])] = np.nan
    ctx.__dict__["score"] = sc
    for a, b in (("2016-01-01", "2022-12-30"), ("2023-01-01", "2026-11-13")):
        pre, post, *_ = A.after_tax(a, b, 0.06)
        print(f"minus best {k}, {a[:4]}..{b[:4]}: pre-tax {pre*100:.1f}%  after-tax {post*100:.1f}%")
    ctx.__dict__["score"] = base
