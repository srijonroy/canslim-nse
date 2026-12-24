"""Fast test bench used by stage.py and stress.py; stage.py checks that it equals canslim.portfolio exactly.

Study of 2026-12-19: can the system make 100% a year? Result: data/research/insights/2026-12-19_hundred-percent.md
usage (from the project folder, PYTHONPATH = project folder): python canslim/studies/hundred_percent/lab.py <folder>
"""
import pickle,numpy as np,pandas as pd,sys
from canslim import portfolio as pf, cashfund as cf
from canslim.picktrack import index_px
G={}
def load(sp):
    if G: return G
    D=pickle.load(open(sp+'/full.pkl','rb')); S,U,P=D['S'],D['U'],D['P']; C0=P['close']; days=C0.loc['2016-01-01':].index
    f=lambda x:x.reindex(days)
    ma={n:C0.ffill(limit=5).rolling(n,min_periods=int(n*.9)).mean() for n in(50,100,200)}
    up=D['ms'].reindex(days).ffill().isin(['CONFIRMED_UPTREND','UPTREND_UNDER_PRESSURE']).values
    base=(U&D['has_f']); rsp=S['rs_ibd'].where(base).rank(axis=1,pct=True); rsu=S['rs_ibd'].where(U).rank(axis=1,pct=True)
    v50=P['volume'].rolling(50,min_periods=40).mean().shift(1); pc=C0.shift(1)
    big=((P['open']>=1.03*pc)&(C0>=1.07*pc)&(P['volume']>=3*v50)); E=np.zeros(C0.shape,bool); ix=C0.index; col={s:i for i,s in enumerate(C0.columns)}
    for s,k in D['ev'].items():
        j=col[s]; bv=big[s].values
        for p0 in ix.searchsorted(pd.to_datetime(k.values)):
            for p in(p0,p0+1):
                if p<len(ix) and bv[p]: E[p,j]=True; break
    ep=pd.DataFrame(E,index=ix,columns=C0.columns).loc[days]&f(U).fillna(False).astype(bool)
    fb=cf.fund_bars(pd.read_parquet(cf.FUND_FILE),index_px('NIFTY50')).reindex(days).ffill()
    G.update(days=days,cols=list(C0.columns),O=f(P['open']).values,C=f(C0).values,S={k:f(v) for k,v in S.items()},base=f(base).fillna(False).astype(bool),rsp=f(rsp),rsu=f(rsu).values,
      ma={k:f(v).values for k,v in ma.items()},up=up,ep=ep.values,ind=[D['ind'].get(s) for s in C0.columns],cfg=D['cfg'],score0=f(D['score']).values.astype(float),ff=fb['fill'].values,fc=fb['close'].values,P=None,slim=None)
    return G
BOOK=dict(trend=True,prox=.85,np_yoy=25,sales=20,cagr3=15,roe=20,rs=.80,npm=True)
def mask(**o):
    r={**BOOK,**o}; S=G['S']; ok=G['base'].copy()
    if r['trend']: ok&=S['trend']==1
    for k,c in(('prox','prox_high'),('np_yoy','np_yoy'),('cagr3','ttm_cagr3'),('roe','roe')):
        if r[k] is not None: ok&=S[c]>=r[k]
    if r['sales'] is not None: ok&=(S['sales_yoy']>=r['sales'])|(S['streak']>=2)
    if r['rs'] is not None: ok&=G['rsp']>=r['rs']
    if r['npm']: ok&=S['npm_chg']>0
    return ok.values
def score(**o): return np.where(mask(**o),G['rsp'].values,np.nan)
def sim(sc,hold=None,n=10,stop=.08,confirm=3,keep=30,maxg=3,cost=.003,trail=0,ep=None,ep_stop=.08,ep_trail=.25,bump=True,ep_mkt=False,fund=False,lag=0,ban=(),a=0,log=False):
    """hold: T x N bool, True = keep (None: in the pool and rank<=keep). ep: gap-up signal array for idle slots."""
    O,C,up,ind=G['O'],G['C'],G['up'],G['ind']; T,M=C.shape; ban=set(ban)
    cash,fu=1.0,0.0; pos={}; sell={}; buy=[]; last={}; eq=np.empty(T-a); ex=np.empty(T-a); tr=[]; FC=.001; q=[]
    for k in range(a,T):
        for s in list(sell):
            p=O[k,s]
            if p!=p: continue
            h=pos.pop(s); cash+=h[0]*p*(1-cost); tr.append((s,h[2],k,p/h[1]*(1-cost)**2-1,h[5],sell.pop(s),h[0]*p*(1-cost)-h[6])); last[s]=k
        if buy:
            port=cash+fu*(G['fc'][k-1] if fund else 0)+sum(h[0]*h[3] for h in pos.values()); slot=port/n; free=cash+(fu*G['ff'][k]*(1-FC) if fund else 0)
            for s,t in buy:
                p=O[k,s]
                if p!=p or s in pos or free<slot*.5 or len(pos)>=n+len(sell): continue
                sp=min(slot,free); pos[s]=[sp*(1-cost)/p,p,k,p,0,t,sp,p]; free-=sp; cash-=sp     # shares,entry,k,last,nfail,tag,spent,peak
            buy=[]
        if fund:
            if cash<-1e-12: fu-=-cash/(G['ff'][k]*(1-FC)); cash=0.0
            elif cash>.01*(cash+fu*G['ff'][k]+sum(h[0]*h[3] for h in pos.values())): fu+=cash*(1-FC)/G['ff'][k]; cash=0.0
        v=0.0
        for s,h in pos.items():
            p=C[k,s]
            if p==p: h[3]=p; h[7]=max(h[7],p)
            v+=h[0]*h[3]
        tot=cash+v+(fu*G['fc'][k] if fund else 0); eq[k-a]=tot; ex[k-a]=v/tot
        row=sc[k]; ok=np.flatnonzero(row==row); ok=ok[np.argsort(-row[ok],kind='stable')]; rank={s:i for i,s in enumerate(ok,1)}
        for s,h in pos.items():
            if s in sell: continue
            if h[5]=='ep':
                if s in rank: h[5]='cs'; h[4]=0
                else:
                    if h[3]<=h[1]*(1-ep_stop): sell[s]='ep stop'
                    elif h[7]>h[1] and h[3]<=h[7]*(1-ep_trail): sell[s]='ep trail'
                    continue
            if stop and h[3]<=h[1]*(1-stop): sell[s]='stop'; continue
            if trail and h[3]<=h[7]*(1-trail): sell[s]='trail'; continue
            good=(rank.get(s,10**9)<=keep) if hold is None else bool(hold[k,s])
            h[4]=0 if good else h[4]+1
            if h[4]>=confirm: sell[s]='rule'
        kept=[s for s in pos if s not in sell]; g={}
        for s in kept: g[ind[s]]=g.get(ind[s],0)+1
        free=n-len(kept); want=[]
        if up[k]:
            for s in ok:
                if len(want)>=n: break
                if s in pos or s in ban or (ind[s] and g.get(ind[s],0)>=maxg): continue
                want.append(s); g[ind[s]]=g.get(ind[s],0)+1
            if ep is not None and bump and len(want)>free:
                for s in sorted([s for s in kept if pos[s][5]=='ep'],key=lambda s:pos[s][3]/pos[s][1])[:len(want)-free]: sell[s]='bumped'; free+=1
        take=[(s,'cs') for s in want[:max(free,0)]]; free-=len(take)
        if ep is not None and free>0 and (up[k] or not ep_mkt):
            c=[s for s in np.flatnonzero(ep[k]) if s not in pos and s not in ban and k-last.get(s,-999)>10 and s not in {x for x,_ in take}]
            c.sort(key=lambda s:-np.nan_to_num(G['rsu'][k,s],nan=-9)); g={}
            for s in [s for s in pos if s not in sell]+[s for s,_ in take]: g[ind[s]]=g.get(ind[s],0)+1
            for s in c:
                if free<=0: break
                if ind[s] and g.get(ind[s],0)>=maxg: continue
                take.append((s,'ep')); g[ind[s]]=g.get(ind[s],0)+1; free-=1
        q.append(take); buy=q.pop(0) if len(q)>lag else []
    e=pd.Series(eq,index=G['days'][a:]); e.attrs['ex']=float(ex.mean()); e.attrs['n']=len(tr)/((T-a)/248)
    for s,h in pos.items(): tr.append((s,h[2],-1,h[3]/h[1]*(1-cost)-1,h[5],'open',h[0]*h[3]-h[6]))
    return (e,tr) if log else e
def st(e,nm=''):
    c=lambda z:((z.iloc[-1]/z.iloc[0])**(365.25/(z.index[-1]-z.index[0]).days)-1)*100; r=e.pct_change().dropna(); sh=lambda z:z.mean()/z.std()*252**.5
    y=e.groupby(e.index.year).last(); y=pd.concat([pd.Series([e.iloc[0]],index=[2015]),y]).pct_change().dropna()*100
    return {'variant':nm,'16-19':c(e[:'2019']),'20-22':c(e['2020':'2022']),'23+':c(e['2023':]),'all':c(e),'DD':(e/e.cummax()-1).min()*100,'Sh16-22':sh(r[:'2022']),'Sh23+':sh(r['2023':]),'inv':e.attrs.get('ex',np.nan)*100,'sells/y':e.attrs.get('n',np.nan),'y>100':int((y>=100).sum()),**{str(k)[2:]:v for k,v in y.items()}}
