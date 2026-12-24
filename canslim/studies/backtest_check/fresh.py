"""Backtest written from scratch from the raw files. Imports nothing from canslim. Only the market state comes from the app (checked in peek.py)."""
import sys,json,re,glob,os,pickle,time; SP=sys.argv[1]; t0=time.time()
import numpy as np,pandas as pd
CL=[1/2,1/3,2/3,1/4,3/4,1/5,2/5,1/10,1/20,3/5,4/5]; px={}; raw={}
for f in glob.glob('data/prices/NSE_*-EQ.parquet'):
    s=os.path.basename(f)[4:-11]
    if not os.path.exists(f'data/fundamentals/{s}.json'): continue
    d=pd.read_parquet(f); d=d[~d.index.duplicated()]
    if len(d)<60: continue
    o,c=d.open.values.astype(float),d.close.values.astype(float); m=np.ones(len(d))
    for i in np.flatnonzero(o[1:]/c[:-1]-1<=-.25)+1:
        r=o[i]/c[i-1]; n=min(CL,key=lambda x:abs(x-r)); m[i]=n if abs(n-r)/r<.02 else r
    k=np.append(np.cumprod(m[::-1])[::-1][1:],1.0)          # product of every later split factor
    px[s]=pd.DataFrame({'o':o*k,'h':d.high.values*k,'c':c*k,'v':d.volume.values/k},index=d.index); raw[s]=pd.Series(c,index=d.index)
ix=pd.DatetimeIndex(sorted(set().union(*[set(x.index) for x in px.values()]))); sy=sorted(px); W={k:pd.DataFrame({s:px[s][k] for s in sy}).reindex(ix) for k in 'ohcv'}; R=pd.DataFrame(raw).reindex(ix)[sy]; del px,raw
c=W['c']; g=lambda a,b:c.shift(a)/c.shift(b)-1; rs=.4*g(0,63)+.2*g(63,126)+.2*g(126,189)+.2*g(189,252); ma={n:c.rolling(n,min_periods=int(n*.9)).mean() for n in(50,150,200)}
tr=(c>ma[50])&(ma[50]>ma[150])&(ma[150]>ma[200])&(ma[200]>ma[200].shift(21)); near=c/W['h'].rolling(252,min_periods=200).max()>=.85
liq0=((c*W['v']).rolling(50,min_periods=40).median()>=3e7)&(c.notna().rolling(252,min_periods=1).sum()>=200); liq=liq0&(c>=20); liqR=liq0&(R>=20); del ma
fl=pd.read_parquet('data/events/result_filings.parquet'); F={s:{k:np.sort(x.ts.values) for k,x in z.groupby('kind')} for s,z in fl.groupby('sym')}
def qend(k): return pd.Timestamp(re.sub(r'\s*\(.*?\)\s*$','',k))+pd.offsets.MonthEnd(0)
def row(t,k):
    r={}
    for a,v in (t.get(k) or {}).items():
        try: r[qend(a)]=v
        except Exception: pass
    return pd.Series(r,dtype=float).dropna()
keys=('has','C','sales','cagr','npm','roe'); out={k:{} for k in keys}; ind={}; first={}
for s in sy:
    J=json.load(open(f'data/fundamentals/{s}.json')); h=J.get('history') or {}; D=lambda k:{pd.Timestamp(a):b for a,b in (h.get(k) or []) if b is not None}; S,N,E=D('Quarter Sales'),D('NPM'),D('EPS'); ind[s]=(J.get('industry') or [None])[-1]
    Q={q:(S[q],N[q]) for q in S if q in N}; t=J.get('quarters') or {}; last=max(Q) if Q else pd.Timestamp('1900-01-01')
    for k,v in (t.get('Sales') or t.get('Revenue') or {}).items():
        try: q=qend(k)
        except Exception: continue
        n=(t.get('Net Profit') or {}).get(k)
        if q>last and v and n is not None: Q[q]=(v,n/v*100)
    if len(Q)<6: continue
    get=lambda q,k:(q-pd.offsets.MonthEnd(3*k)); NP={q:a*b/100 for q,(a,b) in Q.items()}; es=sorted(E); ev=[]; run=0; qs=sorted(Q); ff=F.get(s,{})
    G={q:(None if get(q,4) not in NP else (NP[q]/NP[get(q,4)]-1)*100 if NP[get(q,4)]>0 else 100. if NP[q]>0 else None) for q in qs}
    for q in qs:
        st=next((x for x in es if q<x<=q+pd.Timedelta(days=120)),None); stamp=st or q+pd.Timedelta(days=60 if q.month==3 else 45); hi=min(q+pd.Timedelta(days=150),get(q,-1)+pd.Timedelta(days=1)); ts=None
        for kind in('result','bse','board'):
            for x in ff.get(kind,()):
                x=pd.Timestamp(x)
                if q+pd.Timedelta(days=1)<x<hi and (kind!='board' or any(x<=pd.Timestamp(y)<=x+pd.Timedelta(days=5) for y in ff.get('confirm',()))): ts=x; break
            if ts is not None: break
        if ts is not None: kn=max(stamp,(ts-pd.Timedelta(hours=9,minutes=15)).normalize())
        elif (stamp-q).days<21: kn=q+pd.Timedelta(days=60 if q.month==3 else 45)
        else: kn=stamp
        y=G[q]; p=get(q,4); run=run+1 if y is not None and y>=20 else 0; sg=(Q[q][0]/Q[p][0]-1)*100 if p in Q and Q[p][0]>0 else None
        ttm=lambda z:sum(NP[get(z,i)] for i in range(4)) if all(get(z,i) in NP for i in range(4)) else None; a,b=ttm(q),ttm(get(q,12))
        ev.append((kn,y is not None,y is not None and y>=25,(sg is not None and sg>=20) or run>=2,bool(a and b and a>0 and b>0 and ((a/b)**(1/3)-1)*100>=15),p in Q and Q[q][1]>Q[p][1]))
    e=pd.DataFrame(ev,columns=['k']+list(keys[:5])).sort_values('k',kind='stable').drop_duplicates('k',keep='last').set_index('k').astype(float); e=e.reindex(e.index.union(ix)).ffill().reindex(ix)
    for k in keys[:5]: out[k][s]=e[k]
    a=row(J['annual'],'Net Profit'); b=J['balance']; q=row(b,'Equity Capital').add(row(b,'Reserves'),fill_value=0); r=(a/q).dropna()*100; r.index=pd.DatetimeIndex(r.index)+pd.Timedelta(days=60); r=r[~r.index.duplicated()].sort_index(); out['roe'][s]=(r.reindex(r.index.union(ix)).ffill().reindex(ix)>=20).astype(float)
X={k:pd.DataFrame(v,index=ix).reindex(columns=sy).fillna(0)>0 for k,v in out.items()}; del out
ms=pickle.load(open(SP+'/d18/full.pkl','rb'))['ms']; up=ms.reindex(ix).ffill().isin(['CONFIRMED_UPTREND','UPTREND_UNDER_PRESSURE'])
def passing(liq,fs=0):
    f={k:(v.shift(fs,fill_value=False) if fs else v) for k,v in X.items()}; b=liq&f['has']; r=rs.where(b).rank(axis=1,pct=True); ok=b&tr&near&f['C']&f['sales']&f['cagr']&f['npm']&f['roe']&(r>=.8); return r.where(ok).loc['2016-01-01':'2026-12-18']
days=ix[(ix>='2016-01-01')&(ix<='2026-12-18')]; O,Cc=W['o'].loc[days].values,c.loc[days].values; UP=up.loc[days].values; IN=[ind[s] for s in sy]
def bt(pool,cost=.003,fill=None,a=0):
    """Plain re-telling of the written rules."""
    fill=O if fill is None else fill; pv=pool.values; money=1.; H={}; go,come=[],[]; val=[]; T=[]
    for i in range(a,len(days)):
        for s in go[:]:
            if np.isfinite(fill[i,s]): x=H.pop(s); money+=x['n']*fill[i,s]*(1-cost); T.append((sy[s],days[x['i']],days[i],x['p'],fill[i,s])); go.remove(s)
        if come:
            worth=money+sum(x['n']*x['last'] for x in H.values())
            for s in come:
                p=fill[i,s]
                if np.isfinite(p) and s not in H and money>=worth/20: m=min(worth/10,money); H[s]=dict(n=m*(1-cost)/p,p=p,i=i,last=p,bad=0); money-=m
        for s,x in H.items():
            if np.isfinite(Cc[i,s]): x['last']=Cc[i,s]
        val.append(money+sum(x['n']*x['last'] for x in H.values())); good=[s for s in np.argsort(-np.nan_to_num(pv[i],nan=-1),kind='stable')[:int(np.isfinite(pv[i]).sum())]]; top=set(good[:30])
        for s,x in H.items():
            if s in go: continue
            if x['last']<=x['p']*.92: go.append(s); continue
            x['bad']=0 if s in top else x['bad']+1
            if x['bad']>=3: go.append(s)
        come=[]
        if UP[i]:
            stay=[s for s in H if s not in go]; cnt={}
            for s in stay: cnt[IN[s]]=cnt.get(IN[s],0)+1
            for s in good:
                if len(stay)+len(come)>=10: break
                if s in H or (IN[s] and cnt.get(IN[s],0)>=3): continue
                come.append(s); cnt[IN[s]]=cnt.get(IN[s],0)+1
    e=pd.Series(val,index=days[a:]); return e,T
cg=lambda z:((z.iloc[-1]/z.iloc[0])**(365.25/(z.index[-1]-z.index[0]).days)-1)*100
def say(n,e,T): print(f"{n:52s} {cg(e):5.1f}%/yr  16-19 {cg(e[:'2019']):5.1f} 20-22 {cg(e['2020':'2022']):5.1f} 23+ {cg(e['2023':]):5.1f}  worst {(e/e.cummax()-1).min()*100:5.1f}  trades {len(T)}",flush=True)
base=passing(liq); e,T=bt(base); say('FROM SCRATCH, same rules',e,T); pickle.dump((base,e,T,{'raw20':passing(liqR)}),open(SP+'/chk/fresh.pkl','wb'))
j=days.get_loc(pd.Timestamp('2025-12-31')); y,_=bt(base,a=j); print(f'   2026 so far {100*(y.iloc[-1]-1):.1f}%')
late=lambda p,n:p.shift(n)
say('every result reaches us 5 sessions later',*bt(passing(liq,5))); say('whole list one day late',*bt(late(base,1))); say('whole list three days late',*bt(late(base,3))); say('bought and sold at the next CLOSE, not the open',*bt(base,fill=Cc)); say('double cost (0.6% a side)',*bt(base,cost=.006)); say('Rs 20 floor on the price of that day, not adjusted',*bt(passing(liqR)))
print('secs',round(time.time()-t0))
