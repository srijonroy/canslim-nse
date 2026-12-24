"""Step 2: where the money leaks (missed winners, early sales, perfect-foresight ceiling).

Study of 2026-12-19: can the system make 100% a year? Result: data/research/insights/2026-12-19_hundred-percent.md
usage (from the project folder, PYTHONPATH = project folder): python canslim/studies/hundred_percent/diag.py <folder>
"""
import sys,pickle,numpy as np,pandas as pd
from canslim import portfolio as pf
pd.set_option('display.width',230); pd.set_option('display.max_columns',30)
D=pickle.load(open(sys.argv[1]+'/full.pkl','rb')); S,U,P,sc=D['S'],D['U'],D['P'],D['score']; C=P['close'].ffill(limit=5)
cfg=pf.Config(**{**D['cfg'],'cash_yield':0.0}); r=pf.simulate(sc.loc['2016':],P['open'],P['close'],cfg,D['ms'],D['ind'],start='2016-01-01',end=None,V=P['volume'],L=P['low'])
T=r.trades; e,x=r.equity,r.exposure
print('CHECK CAGR',r.stats)
R=D['rules']; rs=S['rs_ibd'].where(U&D['has_f']).rank(axis=1,pct=True)
rule={'trend':S['trend']==1,'near high':S['prox_high']>=R['prox'],'profit +25%':S['np_yoy']>=R['np_yoy'],'sales +20% or streak':(S['sales_yoy']>=R['sales'])|(S['streak']>=2),
 '3y growth 15%':S['ttm_cagr3']>=R['cagr3'],'ROE 20':S['roe']>=R['roe'],'RS 80':rs>=.8,'margin up':S['npm_chg']>0}
print('\nA. stocks that doubled in the calendar year (liquid at some point)')
rows=[]; miss=[]
for y in range(2016,2027):
    c=C.loc[str(y)]; p0=C.loc[:f'{y-1}-12-31'].iloc[-1]; g=c.iloc[-1]/p0-1; u=U.loc[str(y)].any(); w=g[(g>=1)&u].index; ps=sc.loc[str(y)].notna(); 
    held=set(T[(T.entry_date.dt.year<=y)&(T.exit_date.dt.year>=y)].sym); ever=[s for s in w if ps[s].any()]
    first=[(C.loc[ps.index[ps[s].values.argmax()],s]/p0[s]-1) for s in ever]
    rows.append(dict(year=y,doubled=len(w),ever_passed=len(ever),held=len([s for s in w if s in held]),already_up_when_first_passed=np.median(first) if first else np.nan,system=e.loc[str(y)].iloc[-1]/e.loc[:f'{y-1}-12-31'].iloc[-1]-1 if y>2016 else e.loc['2016'].iloc[-1]-1,invested=x.loc[str(y)].mean(),pool=ps.sum(axis=1).median()))
    for s in w:
        if s in ever: continue
        i=U.loc[str(y),s]; i=i[i].index
        ok=pd.DataFrame({k:v.loc[i,s] for k,v in rule.items()}); miss.append(ok.mean())
print(pd.DataFrame(rows).round(2).to_string(index=False)); print('never-passed doublers: share of liquid days each rule was met\n',pd.DataFrame(miss).mean().round(2).to_dict(),len(miss))
print('\nB. what our trades did'); cv=C; ix=cv.index; N5=None; out=[]
for t in T.itertuples():
    i,j=ix.get_loc(t.entry_date),ix.get_loc(t.exit_date); s=cv[t.sym].values; f=lambda k:s[min(j+k,len(s)-1)]/t.exit-1 if j+k<len(s) else np.nan
    out.append(dict(ret=t.ret,why=t.why,days=j-i,peak_held=s[i:j+1].max()/t.entry-1,after20=f(20),after60=f(60),after120=f(120),max250=s[i:i+250].max()/t.entry-1))
o=pd.DataFrame(out); o['b']=pd.cut(o.ret,[-1,-.05,0,.2,.5,10]); print(o.groupby('b',observed=True).agg(n=('ret','size'),ret=('ret','mean'),days=('days','median'),peak=('peak_held','mean'),a20=('after20','mean'),a60=('after60','mean'),a120=('after120','mean'),max250=('max250','mean')).round(3))
print('reached +100% within 250d of entry:',(o.max250>=1).mean().round(3),'we realised >=+100%:',(o.ret>=1).mean().round(3),'avg realised on those that doubled',o.ret[o.max250>=1].mean().round(3),'their median hold',o.days[o.max250>=1].median())
print('rebuys within 60d of selling:',sum(((T.sym==t.sym)&(T.entry_date>t.exit_date)&(T.entry_date<=t.exit_date+pd.Timedelta(days=90))).any() for t in T.itertuples()),'of',len(T))
print('\nC. ceiling with PERFECT foresight inside our own pool, rebalanced monthly (impossible, shows the limit)')
ms=ix[(ix>='2016')]; me=pd.Series(ms,index=ms).groupby([ms.year,ms.month]).first(); up=D['ms'].reindex(ix).ffill().isin(['CONFIRMED_UPTREND','UPTREND_UNDER_PRESSURE'])
res={n:[] for n in('best 1','best 3','best 5','average','worst 3')}
for a,b in zip(me[:-1],me[1:]):
    q=sc.loc[a].dropna().index; g=(C.loc[b,q]/C.loc[a,q]-1).dropna().sort_values(ascending=False)
    for n,v in(('best 1',g[:1]),('best 3',g[:3]),('best 5',g[:5]),('average',g),('worst 3',g[-3:])): res[n].append(v.mean() if len(v) else 0)
for n,v in res.items(): v=np.array(v); print(f'{n}: {(np.prod(1+v)**(12/len(v))-1):.0%} a year')
