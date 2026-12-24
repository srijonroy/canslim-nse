"""(1) app's backtest pool and trades; (2) cut everything at a past date, recompute, compare; (3) every trade's prices against NSE's bhavcopies."""
import sys,pickle,time; SP=sys.argv[1]
import numpy as np,pandas as pd
from canslim import tune,factors,portfolio as pf
from canslim.exp import Ctx
from canslim.research import FUND_COLS
from canslim.system import market_state
x=Ctx(daily=True); L=x.lab; sc=x.score; cfg=x.cfg(cash_yield=0.0); r=x.run(cfg=cfg,period=('2016-01-01','2026-12-18')); T=r.trades; pickle.dump((sc.loc['2016-01-01':'2026-12-18'],r.equity,T),open(SP+'/chk/app.pkl','wb')); print('app backtest rows',sc.loc['2016':].shape,'CAGR',r.stats['CAGR %'],'trades',len(T),flush=True)
P,fund=L.P,L.fund; all_=sc.loc['2016-06-01':'2026-12-18'].index; rng=np.random.default_rng(7); ds=sorted(rng.choice(len(all_),20,replace=False)); tot=bad=0; mbad=0
for d in all_[ds]:
    i=P['close'].index.get_loc(d); p={k:v.iloc[max(0,i-420):i+1] for k,v in P.items()}; F=factors.price_factors(p); U=factors.universe_mask(p,F); fd={}
    for s,f in fund.items():
        q=f['q'][f['q'].known<=d]
        if len(q)<6: continue
        fd[s]={**f,'q':q,'a_np':f['a_np'][f['a_np'].index+pd.Timedelta(days=60)<=d],'equity':f['equity'][f['equity'].index<=d],'inst':f['inst'][f['inst'].index<=d]}
    S={k:v.loc[[d]] for k,v in F.items()}; FP=factors.fundamental_panel(factors.fundamental_events(fd),pd.DatetimeIndex([d]),[k for k in FUND_COLS if k!='last_ann']); S.update({k:v.reindex(columns=P['close'].columns) for k,v in FP.items()})
    a=set(tune.book_score(S,U.loc[[d]],S['np_yoy'].notna(),x.rules).iloc[0].dropna().index); b=set(sc.loc[d].dropna().index); m=market_state({k:v.iloc[:i+1] for k,v in P.items() if k in('close','volume')}); same=m.iloc[-1]==L.ms.loc[d]; mbad+=not same; tot+=len(b); bad+=len(a^b)
    if a^b or not same: print(f'  {d:%Y-%m-%d} differs',sorted(a^b),'market same',same,flush=True)
print(f'NO-PEEKING: 20 random days, {tot} picks, {bad} picks differ, {mbad} market states differ',flush=True)
syms=set(T.sym); B=pd.read_parquet('data/cache/bhav_eq.parquet',columns=['date','sym','open','close']); B=B[B.sym.astype(str).str.replace('&','and').isin(syms)]; B=B.assign(sym=B.sym.astype(str).str.replace('&','and')).drop_duplicates(['date','sym']).set_index(['sym','date']); n=miss=0; off=[]
for t in T.itertuples():
    for d,p in((t.entry_date,t.entry),(t.exit_date,t.exit)):
        if (t.sym,d) not in B.index: miss+=1; continue
        b=B.loc[(t.sym,d)]; n+=1; g=(p/P['close'].at[d,t.sym])/(float(b.open)/float(b.close))-1
        if abs(g)>.005: off.append((t.sym,str(d)[:10],round(g*100,2)))
print(f'PRICES: {n} fills checked against NSE files, {miss} without a file, {len(off)} off by more than 0.5%',sorted(off,key=lambda z:-abs(z[2]))[:8])
