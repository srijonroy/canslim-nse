"""Step 4: every breakout from a chart base -> events.pkl.

Study of 2026-12-19: can the system follow every rule in the book? Result: data/research/insights/2026-12-19_by-the-book.md
Needs <folder>/d18/full.pkl (studies/hundred_percent/extract.py) and an existing <folder>/book.
usage: python canslim/studies/by_the_book/events.py <folder>
"""
"""Every close above a base's pivot on 1.4x+ volume, for stocks in a book pool that day or within the next 20 sessions."""
import sys,pickle,time
import numpy as np,pandas as pd
from multiprocessing import Pool
from canslim import patterns
def one(a):
    s,df,want=a; c,v=df['close'].values,df['volume'].values; avg=pd.Series(v).rolling(50,min_periods=30).mean().shift(1).values; out=[]
    for t in np.flatnonzero(want):
        if not(np.isfinite(c[t]) and np.isfinite(avg[t]) and v[t]>=1.4*avg[t]): continue
        b=patterns.detect(df.iloc[max(0,t-400):t])
        if b.kind!='none' and np.isfinite(b.pivot) and c[t]>b.pivot: out.append((df.index[t],s,b.kind,float(b.pivot),float(c[t]),float(v[t]/avg[t]),float(b.depth),float(b.weeks),int(b.stage),tuple(b.faults)))
    return out
if __name__=='__main__':
    SP=sys.argv[1]; t0=time.time(); D=pickle.load(open(SP+'/d18/full.pkl','rb')); P=D['P']; Q=pickle.load(open(SP+'/book/P.pkl','rb')); pool=Q['chapter A']|Q['checklist A']; ix=P['close'].index; del D
    near=pool[::-1].astype(float).rolling(21,min_periods=1).max()[::-1].reindex(ix).fillna(0).astype(bool); jobs=[(s,pd.DataFrame({k:P[k][s] for k in('open','high','low','close','volume')}),near[s].values) for s in pool.columns[pool.any()]]; del P,Q
    r=[]
    with Pool(2) as p:
        for x in p.imap_unordered(one,jobs,chunksize=2): r+=x
    E=pd.DataFrame(r,columns=['date','sym','kind','pivot','close','volx','depth','weeks','stage','faults']).sort_values(['date','sym']); E.to_pickle(SP+'/book/events.pkl')
    print(len(jobs),'stocks',len(E),'breakouts',round(time.time()-t0),'s'); print(E.kind.value_counts().to_dict(),'no faults',int((E.faults.map(len)==0).sum())); print(E.faults.explode().dropna().str.replace(r'[\d.%#+()-]+','',regex=True).value_counts().head(9).to_dict()); print(E.groupby(E.date.dt.year).size().to_dict()); print(E[E.date>='2026-01-01'][['date','sym','kind','pivot','close','volx','faults']].tail(12).to_string())
