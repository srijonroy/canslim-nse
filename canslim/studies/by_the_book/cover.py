"""Step 2: those as daily panels -> eps_daily.pkl, and how many stocks pass each checklist rule.

Study of 2026-12-19: can the system follow every rule in the book? Result: data/research/insights/2026-12-19_by-the-book.md
Needs <folder>/d18/full.pkl (studies/hundred_percent/extract.py) and an existing <folder>/book.
usage: python canslim/studies/by_the_book/cover.py <folder>
"""
import sys,pickle,json; SP=sys.argv[1]
import pandas as pd,numpy as np
from pathlib import Path
from canslim import shp
D=pickle.load(open(SP+'/d18/full.pkl','rb')); ev=pickle.load(open(SP+'/book/eps_ev.pkl','rb')); S,U=D['S'],D['U']; days=U.loc['2016-01-01':].index; cols=U.columns
pan={k:pd.DataFrame({s:(lambda x:x.reindex(x.index.union(days)).ffill().reindex(days))(ev[s][k][~ev[s].index.duplicated(keep='last')]) for s in cols if s in ev},index=days).reindex(columns=cols) for k in next(iter(ev.values())).columns}
pickle.dump(pan,open(SP+'/book/eps_daily.pkl','wb')); print('eps days',pan['eps_yoy'].shape,days[-1])
print('coverage of EPS yoy among liquid', round(float((pan['eps_yoy'].notna()&U.loc[days]).sum().sum()/U.loc[days].sum().sum()),3))
base=(U&D['has_f']).loc[days]; rs=S['rs_ibd'].loc[days].where(base).rank(axis=1,pct=True)
c=(S['sales_yoy'].loc[days]>=25)|(pan['sales25_or_accel']==1); r={'eligible':base}
r['C eps>=25']=r['eligible']&(pan['eps_yoy']>=25); r['C sales']=r['C eps>=25']&(pan['sales25_or_accel']==1)
r['A 3x25%']=r['C sales']&(pan['fy3_25']==1); r['A roe17']=r['A 3x25%']&(S['roe'].loc[days]>=17); r['margin']=r['A roe17']&(S['npm_chg'].loc[days]>0); r['L rs80']=r['margin']&(rs>=.8); r['near high 15%']=r['L rs80']&(S['prox_high'].loc[days]>=.85)
for k,v in r.items(): n=v.sum(axis=1); print(f'{k:15s} median {n.median():6.1f} mean {n.mean():6.1f} 2016-19 {n[:"2019"].mean():6.1f} 2020-22 {n["2020":"2022"].mean():6.1f} 2023+ {n["2023":].mean():6.1f} today {n.iloc[-1]}')
pickle.dump(r,open(SP+'/book/pools.pkl','wb'))
e=r['near high 15%']; syms=list(e.columns[e.any()]); w=r['C sales'].loc[:]; wide=list(w.columns[(w&(rs>=.8)).any()])
have=[s for s in syms if (shp.OUT/f'{s}.json').exists()]; hw=[s for s in wide if (shp.OUT/f'{s}.json').exists()]
print('ever in strict pool',len(syms),'with institution data',len(have),'| wide candidates',len(wide),'with data',len(hw))
