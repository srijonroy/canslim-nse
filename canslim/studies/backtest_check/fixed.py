"""App's rules with the 3-year growth figure never carried over from an older quarter. Same data as the quoted 22.9%."""
import sys,pickle; SP=sys.argv[1]; sys.path.insert(0,'canslim/studies/hundred_percent')
import numpy as np,pandas as pd,lab
from canslim import data
G=lab.load(SP+'/d18'); days,cols=G['days'],G['cols']; fund=data.fundamentals(); V={};K={};Y={}
for s in cols:
    if s not in fund: continue
    q=fund[s]['q']; kn=q.known; n=q.np.dropna()
    if len(q)<6 or not len(n): continue
    n=n.reindex(pd.date_range(n.index.min(),n.index.max(),freq='QE')) if set(n.index.month)<={3,6,9,12} else n
    t=n.rolling(4).sum(); u=t.shift(12); v=(((t/u)**(1/3)-1)*100).where((t>0)&(u>0)); k=pd.Series(0,index=n.index); k[(u<=0)&(t>0)]=2; k[(t<=0)]=3; k[u.isna()|t.isna()]=1
    p=n.shift(4); y=((n/p-1)*100).where(p>0,np.where(n>0,100.,np.nan)).where(p.notna())
    real=q.index[q.np.notna()]; f=lambda x,fill:(lambda z:z[~z.index.duplicated(keep='last')].sort_index())(pd.Series(x.reindex(real).fillna(fill).values,index=kn[real].values))
    g=lambda z:z.reindex(z.index.union(days)).ffill().reindex(days)
    V[s],K[s],Y[s]=g(f(v,-999.)),g(f(k,1)),g(f(y,-999.))
V,K,Y=(pd.DataFrame(x,index=days).reindex(columns=cols).values for x in(V,K,Y)); s0=G['score0']; new=V>=15
free=lab.score(cagr3=None); ok0=s0==s0; S=lambda m:np.where(m,G['rsp'].values,np.nan)
yo=Y>=25; P={'AS THE APP RUNS NOW':ok0,'fix only: missing quarters':ok0&~((K==1)&~new),'fix only: loss 3 years ago':ok0&~((K==2)&~new),'BOTH FIXED (unknown = fail)':(free==free)&new&yo,'both fixed, loss then profit now = pass':(free==free)&yo&(new|(K==2)),'app now, CUPID never allowed':ok0&(np.array(cols)!='CUPID')[None,:]}
a=list(days).index(pd.Timestamp('2025-12-31')); b=list(days).index(pd.Timestamp('2026-09-30')); R=[]; E={}
for n,m in P.items():
    for ep in((None,G['ep']) if n.isupper() or n.startswith(('BOTH','AS')) else (None,)):
        e=lab.sim(S(m),ep=ep); r=lab.st(e,n+(' + gap-ups' if ep is not None else '')); E[r['variant']]=e
        for nm,i in(('2026',a),('since 30Sep',b)): z=lab.sim(S(m),ep=ep,a=i); r[nm]=(z.iloc[-1]/z.iloc[0]-1)*100
        R.append({k:r[k] for k in('variant','16-19','20-22','23+','all','DD','inv','2026','since 30Sep','16','17','18','19','20','21','22','23','24','25')})
pd.set_option('display.width',260); pd.set_option('display.max_columns',40); T=pd.DataFrame(R); print(T.round(1).to_string(index=False)); T.to_csv(SP+'/chk/fixed.csv',index=False)
l=lambda m:[cols[j] for j in np.flatnonzero(m[-1])]; print('today, app:',l(P['AS THE APP RUNS NOW'])); print('today, fixed:',l(P['BOTH FIXED (unknown = fail)']))
m=P['BOTH FIXED (unknown = fail)'][b:]; o=ok0[b:]; print('since 30 Sep wrongly passed (days):',{cols[j]:int((o&~m)[:,j].sum()) for j in np.flatnonzero((o&~m).any(0))},'| wrongly left out:',{cols[j]:int((m&~o)[:,j].sum()) for j in np.flatnonzero((m&~o).any(0))})
i=cols.index('CUPID'); print('CUPID app 3y growth',float(G['S']['ttm_cagr3'].iloc[-1,i]),'state',K[-1,i]); t=lab.sim(S(P['BOTH FIXED (unknown = fail)']),a=b,log=True)[1]; print('since 30 Sep trades, fixed:',[(cols[x[0]],round(x[3]*100,1),x[5]) for x in t])
