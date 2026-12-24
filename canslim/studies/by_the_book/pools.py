"""Step 3: pools under both readings of the annual-earnings rule.

Study of 2026-12-19: can the system follow every rule in the book? Result: data/research/insights/2026-12-19_by-the-book.md
Needs <folder>/d18/full.pkl (studies/hundred_percent/extract.py) and an existing <folder>/book.
usage: python canslim/studies/by_the_book/pools.py <folder>
"""
"""Book pools on daily data. Two readings of rule A: 'list' = checklist rule 2 (each of 3 years +25%), 'chapter' = ch.4 (up in each of 3 years, 25%+ a year)."""
import sys,pickle; SP=sys.argv[1]
import pandas as pd,numpy as np
from canslim import data,factors,shp
D=pickle.load(open(SP+'/d18/full.pkl','rb')); S,U=D['S'],D['U']; days=U.loc['2016-01-01':].index; cols=U.columns; pan=pickle.load(open(SP+'/book/eps_daily.pkl','rb')); fund=data.fundamentals()
import json
from canslim.experiments import strict_book as sb
out={k:{} for k in('up3','cagr','prevq')}
for s in cols:
    if s not in fund: continue
    q=fund[s]['q']
    if len(q)<8: continue
    p=sb.ROOT/'data'/'fundamentals'/f'{s}.json'; eps=data._dated((json.loads(p.read_text()).get('history') or {}).get('EPS')) if p.exists() else pd.Series(dtype=float)
    st=[]
    for qe in q.index:
        l=eps.index[(eps.index>qe)&(eps.index<=qe+pd.Timedelta(days=120))]; st.append(eps[l[0]] if len(l) else np.nan)
    st=pd.Series(st,index=q.index); t=q.np.rolling(4).sum(); r=(t/st).where((t>0)&(st>0)).ffill(); f=r.first_valid_index(); r=r.fillna(r[f]) if f is not None else pd.Series(1.0,index=q.index)
    e=q.np/r; e4=e.shift(4); yoy=pd.Series(np.where(e4>0,(e/e4-1)*100,np.where(e>0,100.,np.nan)),index=q.index)
    fy=pd.Series([d.year+(d.month>3) for d in q.index],index=q.index); g=pd.DataFrame({'e':e,'fy':fy,'known':q.known}).groupby('fy'); y=pd.DataFrame({'e':g.e.sum(),'n':g.e.count(),'known':g.known.max()}); y=y[y.n==4].reindex(range(int(fy.min()),int(fy.max())+1)); E=y.e
    up3=((E>E.shift(1))&(E.shift(1)>E.shift(2))&(E.shift(2)>E.shift(3))&(E.shift(3)>0)).astype(float); c=(((E/E.shift(3))**(1/3)-1)*100).where((E>0)&(E.shift(3)>0))
    def put(k,v,kn):
        x=pd.Series(v.values,index=kn.values); x=x[x.index.notna()]; x=x[~x.index.duplicated(keep='last')].sort_index(); out[k][s]=x.reindex(x.index.union(days)).ffill().reindex(days)
    ok=y.known.notna(); put('up3',up3[ok],y.known[ok]); put('cagr',c[ok],y.known[ok]); put('prevq',yoy.shift(1),q.known)
pan.update({k:pd.DataFrame(v,index=days).reindex(columns=cols) for k,v in out.items()})
base=(U&D['has_f']).loc[days]; rs=S['rs_ibd'].loc[days].where(base).rank(axis=1,pct=True); pan['rs']=rs; pan['group']=factors.group_rs(rs,D['ind']).where(base).rank(axis=1,pct=True)
pickle.dump(pan,open(SP+'/book/eps_daily.pkl','wb'))
L=lambda k:S[k].loc[days]
C=base&(pan['eps_yoy']>=25)&(pan['sales25_or_accel']==1); tail=(L('roe')>=17)&(L('npm_chg')>0)&(rs>=.8)
P={'chapter A':C&tail&(pan['up3']==1)&(pan['cagr']>=25),'checklist A':C&tail&(pan['fy3_25']==1)}
P['live rules']=D['score'].loc[days].notna()
P['chapter A, 2 strong qtrs']=P['chapter A']&(pan['prevq']>=25); P['chapter A, RS85']=P['chapter A']&(rs>=.85); P['chapter A, top-20% group']=P['chapter A']&(pan['group']>=.8)
for k,v in P.items(): n=v.sum(axis=1); print(f'{k:26s} median {n.median():5.1f} | mean 16-19 {n[:"2019"].mean():5.1f} 20-22 {n["2020":"2022"].mean():5.1f} 23+ {n["2023":].mean():5.1f} today {n.iloc[-1]} days with none {(n==0).mean():.0%}')
pickle.dump(P,open(SP+'/book/P.pkl','wb')); c=P['chapter A']|P['checklist A']; sy=list(c.columns[c.any()]); miss=[s for s in sy if not (shp.OUT/f'{s}.json').exists()]
print('candidates',len(sy),'missing institution data',len(miss)); open(SP+'/book/missing.txt','w').write(','.join(miss))
h=shp.history([s for s in sy if s not in miss][0]); print(h.tail(2).to_string())
print('today, chapter:',list(cols[P['chapter A'].iloc[-1]]),'| checklist:',list(cols[P['checklist A'].iloc[-1]]),'| live:',list(cols[P['live rules'].iloc[-1]]))
