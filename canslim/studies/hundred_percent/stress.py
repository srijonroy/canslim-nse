"""Step 4: tries to break "earnings gap-ups in the idle slots" and gives the odds of a 100% year.

Study of 2026-12-19: can the system make 100% a year? Result: data/research/insights/2026-12-19_hundred-percent.md
usage (from the project folder, PYTHONPATH = project folder): python canslim/studies/hundred_percent/stress.py <folder>
"""
import sys; SP=sys.argv[1]; sys.path.insert(0,__file__.replace('\\','/').rsplit('/',1)[0])
import numpy as np,pandas as pd,pickle
from concurrent.futures import ProcessPoolExecutor
import lab
PAR={'3%/7%/3x (base)':(1.03,1.07,3),'open 2%':(1.02,1.07,3),'open 4%':(1.04,1.07,3),'close 5%':(1.03,1.05,3),'close 10%':(1.03,1.10,3),'volume 2x':(1.03,1.07,2),'volume 4x':(1.03,1.07,4),'no open gap needed':(0,1.07,3)}
def prep():
    G=lab.load(SP); D=pickle.load(open(SP+'/full.pkl','rb')); P=D['P']; C=P['close']; ix=C.index; col={s:i for i,s in enumerate(C.columns)}; pc=C.shift(1); v50=P['volume'].rolling(50,min_periods=40).mean().shift(1); U=D['U'].reindex(G['days']).fillna(False).astype(bool).values
    near=np.zeros(C.shape,bool); w=[]
    for s,k in D['ev'].items():
        for p0 in ix.searchsorted(pd.to_datetime(k.values)): w.append((p0,col[s])); near[max(p0-1,0):p0+4,col[s]]=True
    out={}; cut=ix.searchsorted(G['days'][0])
    for n,(a,b,x) in PAR.items():
        big=((P['open']>=a*pc)&(C>=b*pc)&(P['volume']>=x*v50)).values; E=np.zeros(C.shape,bool)
        for p0,j in w:
            for p in(p0,p0+1):
                if p<len(ix) and big[p,j]: E[p,j]=True; break
        out[n]=E[cut:]&U
        if n.startswith('3%'): out['same jump, NOT on results']=(big&~near)[cut:]&U
    H,L=P['high'].values[cut:],P['low'].values[cut:]; out['lock']=(H==L); out['U']=U; assert (out['3%/7%/3x (base)']==G['ep']).all()
    np.savez(SP+'/ep.npz',**out); return out
X={}
def init():
    lab.load(SP); z=np.load(SP+'/ep.npz'); X.update({k:z[k] for k in z.files}); lab.G['U']=X['U']
def job(a):
    nm,ep,kw=a; G=lab.G; kw=dict(kw); O=G['O']; a0=0
    if kw.pop('lock',0): G['O']=np.where(X['lock'],np.nan,O)
    s=kw.pop('start',None)
    if s: a0=G['days'].searchsorted(pd.Timestamp(s))
    if isinstance(ep,int):
        r=np.random.default_rng(ep); B=X['3%/7%/3x (base)']; E=np.zeros_like(B)
        for k in np.flatnonzero(B.any(1)): c=np.flatnonzero(G['U'][k]); E[k,r.choice(c,B[k].sum(),replace=False)]=True
    else: E=X[ep] if ep else None
    e,t=lab.sim(G['score0'],ep=E,log=True,a=a0,**kw); G['O']=O; return nm,e,t
B='3%/7%/3x (base)'
if __name__=='__main__':
    pd.set_option('display.width',250); pd.set_option('display.max_columns',40); pd.set_option('display.max_rows',200); prep(); init(); G=lab.G
    def best(ep,n=10):
        _,_,t=job(('',ep,dict(n=n))); d=pd.DataFrame(t,columns=['s','a','b','ret','tag','why','pnl']); return d.groupby('s').ret.sum().nlargest(5).index.tolist(),d
    b0,_=best(None); b1,d1=best(B); b5,_=best(B,5)
    J=[('LIVE',None,{}),('+GAPS',B,{}),('+GAPS 5 slots',B,dict(n=5)),('+GAPS 7 slots',B,dict(n=7)),('+GAPS fund',B,dict(fund=True))]
    J+=[(f'signal {k}',k,{}) for k in PAR if k!=B]+[(f'gap stop {x:.0%}',B,dict(ep_stop=x)) for x in(.05,.12)]+[(f'gap trail {x:.0%}',B,dict(ep_trail=x)) for x in(.15,.20,.35)]
    J+=[('LIVE buys 1 day late',None,dict(lag=1)),('+GAPS buys 1 day late',B,dict(lag=1)),('LIVE cost 0.6%',None,dict(cost=.006)),('+GAPS cost 0.6%',B,dict(cost=.006)),('+GAPS cost 1%',B,dict(cost=.01)),('+GAPS no fill on locked days',B,dict(lock=1)),
        ('LIVE without its 5 best stocks',None,dict(ban=b0)),('+GAPS without its 5 best stocks',B,dict(ban=b1)),('+GAPS 5 slots without 5 best',B,dict(n=5,ban=b5)),('+GAPS 5 slots cost 0.6%',B,dict(n=5,cost=.006)),('+GAPS 5 slots 1 day late',B,dict(n=5,lag=1)),('same jump, NOT on results','same jump, NOT on results',{})]
    J+=[(f'random {i}',i,{}) for i in range(40)]+[('YTD LIVE',None,dict(start='2025-12-31')),('YTD +GAPS',B,dict(start='2025-12-31')),('YTD +GAPS 5 slots',B,dict(n=5,start='2025-12-31')),('30SEP LIVE',None,dict(start='2026-09-30')),('30SEP +GAPS',B,dict(start='2026-09-30')),('30SEP +GAPS 5 slots',B,dict(n=5,start='2026-09-30'))]
    with ProcessPoolExecutor(4,initializer=init) as ex: R=list(ex.map(job,J))
    E={n:e for n,e,_ in R}; rows=[lab.st(e,n) for n,e,_ in R if not n.startswith(('random','YTD','30SEP'))]; print(pd.DataFrame(rows).round(1).to_string(index=False))
    q=pd.DataFrame([lab.st(e,n) for n,e,_ in R if n.startswith('random')]); print('\n40 runs with RANDOM liquid stocks in the same slots, same exits:'); print(q[['16-19','20-22','23+','all','DD']].describe().loc[['mean','min','max']].round(1).to_string())
    print('\nfrom 31 Dec 2025 / 30 Sep 2026 to',G['days'][-1].date(),{n:f'{e.iloc[-1]/e.iloc[0]-1:+.1%}' for n,e in E.items() if n.startswith(('YTD','30SEP'))})
    d1['yr']=[G['days'][k].year for k in d1.a]; print('\ntrades by type'); print(d1.groupby('tag').ret.agg(['size','mean','median',lambda z:(z>0).mean(),lambda z:(z>=1).sum()]).round(3)); print('gap signals a year',pd.Series(X[B].sum(1),index=G['days']).groupby(G['days'].year).sum().to_dict()); print('best 5',[G['cols'][s] for s in b1]); print('share of one-price days after a signal',X['lock'][1:][X[B][:-1]].mean().round(3))
    rng=np.random.default_rng(1); print('\nchance in a random year (blocks of 21 days from 2016-26 history, 20,000 draws)')
    for n,L in(('LIVE',1),('+GAPS',1),('+GAPS 7 slots',1),('+GAPS 5 slots',1),('+GAPS',1.5),('+GAPS',2),('+GAPS 5 slots',1.5),('+GAPS 5 slots',2)):
        e=E[n]; r=e.pct_change().fillna(0).values*L-(L-1)*e.attrs['ex']*.12/248; s=rng.integers(0,len(r)-21,(20000,12)); y=np.prod(1+r[(s[...,None]+np.arange(21)).reshape(20000,-1)[:,:248]],axis=1)-1; c=np.cumprod(1+r); yrs=pd.Series(c,index=e.index); yy=pd.concat([pd.Series([1.0]),yrs.groupby(e.index.year).last()]).pct_change().dropna()
        print(f'{n} x{L}: {c[-1]**(365.25/(e.index[-1]-e.index[0]).days)-1:.0%}/yr, worst fall {(c/np.maximum.accumulate(c)-1).min():.0%} | median year {np.median(y):+.0%}, P(>=100%) {np.mean(y>=1):.0%}, P(loss) {np.mean(y<0):.0%}, P(lose 20%+) {np.mean(y<=-.2):.0%} | actual years >=100%: {(yy.values>=1).sum()} of 11')
    pickle.dump({n:E[n] for n in('LIVE','+GAPS','+GAPS 5 slots')},open(SP+'/final.pkl','wb'))
