import sys,pickle,json,collections; SP=sys.argv[1]
import numpy as np,pandas as pd
from canslim import data,factors
sc,eq,T=pickle.load(open(SP+'/chk/app.pkl','rb')); b=pickle.load(open(SP+'/chk/fresh.pkl','rb'))[0].reindex(sc.index); cols=sc.columns.union(b.columns); A=sc.reindex(columns=cols).notna(); B=b.reindex(columns=cols).notna(); M=A&~B
syms=list(M.columns[M.any()]); fund=data.fundamentals(); rows=[]
for s in syms:
    q=fund[s]['q'].copy(); ks=q.known; np_=q.np; ix=q.index; qe=lambda d,k:d-pd.offsets.MonthEnd(3*k)
    for d in M.index[M[s]]:
        z=q[q.known<=d]; i=len(z)-1; last=z.index[-1]; why=[]
        def at(k): return np_.get(qe(last,k),np.nan)
        # what a correct calendar lookup finds, against what "n rows back" finds
        ttm=sum(at(k) for k in range(4)); t12=sum(at(k) for k in range(12,16)); ry=ix[i-12] if i>=12 else pd.NaT; g4=ix[i-4] if i>=4 else pd.NaT
        if g4!=qe(last,4): why.append('yoy: compares the wrong quarter')
        if not(at(4)>0) and not(at(0)>0): why.append('yoy: loss now and then, old value kept')
        if np.isnan(t12): why.append('3y: quarters missing'+(', compares with an older one' if ry!=qe(last,12) else ', old value kept'))
        elif t12<=0: why.append('3y: loss 3 years ago, old value kept')
        elif not ttm>0: why.append('3y: loss now, old value kept')
        rows.append((s,d,' + '.join(why) or 'other'))
R=pd.DataFrame(rows,columns=['s','d','why']); print(R.why.value_counts().to_string()); print(); print(R.groupby('why').s.agg(lambda x:', '.join(x.value_counts().index[:9])).to_string())
R.to_pickle(SP+'/chk/why.pkl')
pnl=T.assign(y=pd.to_datetime(T.entry_date).dt.year); key=set(zip(R.s,R.d)); dl=list(sc.index); ps={d:dl[i-1] for i,d in enumerate(dl) if i}; pnl['doubt']=[(s,ps.get(pd.Timestamp(e))) in key for s,e in zip(pnl.sym,pnl.entry_date)]; print('\napp trades bought on a doubtful pass',pnl.groupby('doubt').ret.agg(['size','mean','median','sum']).round(3).to_string()); print(pnl[pnl.doubt].sort_values('ret',ascending=False)[['sym','entry_date','exit_date','ret']].head(10).to_string())
q=fund['CUPID']['q']; print(q.loc['2019':,['sales','npm','np','known']].to_string()); J=json.load(open('data/fundamentals/CUPID.json')); print(J['basis'],J['annual']['Net Profit'])
for s in('SCHNEIDER','VIPIND','STAR','TRENT','GVPIL'):
    x=fund[s]['q']; gaps=[str(a.date()) for a,b in zip(x.index[:-1],x.index[1:]) if (b-a).days>100]; print(s,'gaps after',gaps[-4:],'last np',x.np.tail(18).round(0).tolist())
