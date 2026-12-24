"""Each book entry rule swapped into the live rules alone, on correct daily data.

Study of 2026-12-19: can the system follow every rule in the book? Result: data/research/insights/2026-12-19_by-the-book.md
Needs <folder>/d18/full.pkl (studies/hundred_percent/extract.py) and an existing <folder>/book.
usage: python canslim/studies/by_the_book/fix.py <folder>
"""
import sys,pickle,dataclasses; SP=sys.argv[1]
import numpy as np,pandas as pd
from canslim import portfolio as pf
D=pickle.load(open(SP+'/d18/full.pkl','rb')); pan=pickle.load(open(SP+'/book/eps_daily.pkl','rb')); days=pan['rs'].index; S={k:v.loc[days] for k,v in D['S'].items()}; rs=pan['rs']; base=rs.notna(); r=D['rules']; cg=pickle.load(open(SP+'/book/eps_ev.pkl','rb'))
O,C=(D['P'][k].loc['2015-06-01':].astype(float) for k in('open','close')); ms,ind=D['ms'],D['ind']; del D
def pool(eps=0,A=0,sales=0,npm=1,roe=None):
    ok=base&(S['trend']==1)&(S['prox_high']>=.85)&((pan['eps_yoy'] if eps else S['np_yoy'])>=25)&(rs>=.8)
    ok&=(pan['sales25_or_accel']==1) if sales else ((S['sales_yoy']>=20)|(S['streak']>=2))
    ok&=((pan['fy3_25']==1)&(S['roe']>=17)) if A==1 else ((pan['up3']==1)&(pan['cagr']>=25)&(S['roe']>=17)) if A==2 else (((pan['eps_cagr3'] if eps else S['ttm_cagr3'])>=15)&(S['roe']>=20))
    return rs.where(ok&(S['npm_chg']>0))
cfg=pf.Config(n=10,keep_rank=30,stop=.08,market='no_new',cost=.003,cash_yield=0,max_per_group=3,sell_confirm=3)
for n,k in {'live':{},'EPS instead of profit':dict(eps=1),'A: checklist (3 x 25%)':dict(A=1),'A: chapter (up 3 yrs, 25%/yr)':dict(A=2),'book sales rule':dict(sales=1),'EPS + book sales':dict(eps=1,sales=1)}.items():
    sc=pool(**k); x=pf.simulate(sc,O,C,cfg,ms,ind,start=days[0]); e=x.equity; g=lambda z:((z.iloc[-1]/z.iloc[0])**(365.25/(z.index[-1]-z.index[0]).days)-1)*100; y=pf.simulate(sc.loc['2025-12-31':],O,C,cfg,ms,ind,start='2025-12-31').equity
    print(f"{n:32s} 16-19 {g(e[:'2019']):5.1f} 20-22 {g(e['2020':'2022']):5.1f} 23+ {g(e['2023':]):5.1f} all {g(e):5.1f} worst {(e/e.cummax()-1).min()*100:6.1f} invested {x.exposure.mean()*100:3.0f}% trades/yr {len(x.trades)/11:4.0f} 2026 {(y.iloc[-1]-1)*100:5.1f}",flush=True)
