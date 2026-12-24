"""V3 random stocks on the gap-up days, V4 bootstrap, V2 fills against the app's trades."""
import sys; sys.path.insert(0,'canslim/studies/recheck'); from trade import *
from concurrent.futures import ProcessPoolExecutor
f=sys.argv[1]; G={}
def init(): G['D']=load(f); G['L']=[np.flatnonzero(x) for x in G['D']['liq']]
def rnd(k):
    r=np.random.default_rng(k); return cagr(run(G['D'],pick=lambda i,n:[int(x) for x in r.choice(G['L'][i],n,replace=False)]))
if __name__=='__main__':
    init(); D=G['D']; bk=[]; E={'A':run(D,gold=False,gaps=False),'B':run(D,gaps=False),'D':run(D,book=bk)}; E['N']=pd.Series(D['n5'],index=D['days']).ffill().loc[E['A'].index]
    with ProcessPoolExecutor(6,initializer=init) as ex: q=np.array(list(ex.map(rnd,range(200),chunksize=5)))
    d=cagr(E['D']); print(f"V3 gap-ups {d:.1f} | 200 random runs: median {np.median(q):.1f}, 95th pct {np.percentile(q,95):.1f}, best {q.max():.1f} | beaten {(q<d).mean():.1%}")
    M=pd.DataFrame({k:np.log(v.groupby(v.index.to_period('M')).last()).diff() for k,v in E.items()}).dropna().values; r=np.random.default_rng(1); n=len(M); L=6
    X=np.array([M[(r.integers(0,n,n//L+1)[:,None]+np.arange(L)).ravel()[:n]%n].sum(0) if 0 else M[((r.integers(0,n,n//L+1)[:,None]+np.arange(L)).ravel()[:n])%n].sum(0) for _ in range(20000)])*12/n
    for k,j in (('A',0),('B',1),('N',3)): print(f"V4 D not ahead of {k}: {(X[:,2]<=X[:,j]).mean():.1%}")
    print('V4 D a year, 90% range', np.round((np.exp(np.percentile(X[:,2],[5,50,95]))-1)*100,1))
    T=pd.DataFrame(bk,columns=['j','gap','i','o','e','x','paid','got','why']); T['s']=[D['syms'][j] for j in T.j]; T['in']=D['days'][T.i]; T.to_pickle(sys.argv[2]+'/tradesD.pkl')
    a=pd.read_csv('data/tune/grid/trades.csv'); print('app trades',len(a),a.columns.tolist(),'| mine',len(T)); print(a.head(3).to_string())
    pn=(T.got-T.paid); w=pn.groupby(T.s).sum().sort_values(ascending=False); print('top 5 stocks',w.index[:5].tolist()); print('D without its 5 best',{k:round(v,1) for k,v in stats(run(D,drop=[D['syms'].index(s) for s in w.index[:5]])).items()})
