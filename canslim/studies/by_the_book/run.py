"""Step 5: backtests (second argument: inst = with institutional ownership).

Study of 2026-12-19: can the system follow every rule in the book? Result: data/research/insights/2026-12-19_by-the-book.md
Needs <folder>/d18/full.pkl (studies/hundred_percent/extract.py) and an existing <folder>/book.
usage: python canslim/studies/by_the_book/run.py <folder>
"""
"""Book versions vs the live rules. Versions fixed before any result was seen. Idle cash earns 0; 0.3% a side; next-open fills."""
import sys,pickle,dataclasses; SP,STAGE=sys.argv[1:3]
import numpy as np,pandas as pd
from canslim import portfolio as pf,shp
from canslim.picktrack import index_px
D=pickle.load(open(SP+'/d18/full.pkl','rb')); Q=pickle.load(open(SP+'/book/P.pkl','rb')); pan=pickle.load(open(SP+'/book/eps_daily.pkl','rb')); EV=pd.read_pickle(SP+'/book/events.pkl')
live=D['score'].loc['2016-01-01':].astype(float); days=live.index; rs=pan['rs']; ind=D['ind']; ms=D['ms']; use=(Q['chapter A']|Q['checklist A']|live.notna()).any(); cols=live.columns[use]
O,C,V=(D['P'][k].loc['2015-06-01':,cols].astype(float) for k in('open','close','volume')); live=live[cols]; rs=rs[cols]; Q={k:v[cols] for k,v in Q.items()}; pan={k:v[cols] for k,v in pan.items()}; del D
def brk(strict):
    """Buy signal: broke out of a base within the last 20 sessions (strict: today) and still within 5% of the pivot."""
    m=pd.DataFrame(False,index=days,columns=cols); pos={d:i for i,d in enumerate(days)}; c=C.loc[days]
    for e in EV.itertuples():
        if e.date not in pos or e.sym not in m: continue
        if strict and (e.faults or e.volx<1.5): continue
        if not strict and any(f.startswith(('too deep','V-shaped')) for f in e.faults): continue
        i=pos[e.date]
        for k in range(i,min(i+(1 if strict else 21),len(days))):
            p=c[e.sym].iat[k]
            if e.pivot*.92<p<=e.pivot*1.05: m.iat[k,m.columns.get_loc(e.sym)]=True
    return m
LIVE=pf.Config(n=10,keep_rank=30,stop=.08,market='no_new',cost=.003,cash_yield=0,max_per_group=3,sell_confirm=3); BOOK=dataclasses.replace(LIVE,keep_rank=10**10,profit_take=.20,hold8=True,sell_confirm=0); R=dataclasses.replace
S=lambda m:rs.where(m); ch,cl=Q['chapter A'],Q['checklist A']; bl,bs=brk(False),brk(True); X={}
X['LIVE (main portfolio rules)']=(live,LIVE,None)
X['checklist entry, our sells']=(S(cl),LIVE,None); X['chapter entry, our sells']=(S(ch),LIVE,None)
if STAGE=='inst':
    syms=[s for s in cols if (Q['chapter A']|Q['checklist A'])[s].any()]; inst=(shp.panel('inst_n_chg',days,syms)>0)&(shp.panel('mf_n',days,syms)>=1); inst=inst.reindex(columns=cols).fillna(False).astype(bool); n=(ch&inst).sum(axis=1); print('chapter + institutions: median',n.median(),'mean',round(n.mean(),1),'today',list(cols[(ch&inst).iloc[-1]]))
    full=cl&inst&(pan['prevq']>=25)&(rs>=.85); print('whole checklist: days with any stock',f'{(full.sum(axis=1)>0).mean():.0%}','today',list(cols[full.iloc[-1]]))
    X['1 WHOLE CHECKLIST + textbook breakout + book sells']=(S(full),BOOK,bs); X['2 whole checklist + lenient breakout + book sells']=(S(full),BOOK,bl)
    X['3 FULL BOOK (chapters): + institutions + breakout + book sells']=(S(ch&inst),BOOK,bl); X['4 as 3, no waiting for a breakout']=(S(ch&inst),BOOK,None); X['5 as 4, our sells']=(S(ch&inst),LIVE,None)
X['chapter + breakout + book sells']=(S(ch),BOOK,bl); X['  same, 6 slots']=(S(ch),R(BOOK,n=6),bl); X['  same, add at +2.5% and +5%']=(S(ch),R(BOOK,pyramid=((0,.5),(.025,.3),(.05,.2))),bl); X['  same, go to cash in corrections']=(S(ch),R(BOOK,market_exit='losers',exit_ma50=True),bl)
X['chapter + breakout, our sells']=(S(ch),LIVE,bl); X['chapter, no breakout, book sells']=(S(ch),BOOK,None); X['live entry, book sells']=(live,BOOK,None)
rows=[]; cu={}
for k,(sc,cfg,ok) in X.items():
    f=lambda a:pf.simulate(sc.loc[a:],O,C,cfg,ms,ind,start=a,entry_ok=ok,V=V); r=f(days[0]); e=r.equity; cu[k]=e; g=lambda z:((z.iloc[-1]/z.iloc[0])**(365.25/(z.index[-1]-z.index[0]).days)-1)*100; y=f(pd.Timestamp('2025-12-31')); q=f(pd.Timestamp('2026-09-30')); dr=e.pct_change().dropna()
    rows.append({'version':k,'16-19':g(e[:'2019']),'20-22':g(e['2020':'2022']),'23+':g(e['2023':]),'all %/yr':g(e),'worst':(e/e.cummax()-1).min()*100,'Sharpe0':dr.mean()/dr.std()*252**.5,'invested':r.exposure.mean()*100,'trades':len(r.trades),'won%':(r.trades.ret>0).mean()*100 if len(r.trades) else np.nan,'2026':(y.equity.iloc[-1]-1)*100,'since 30Sep':(q.equity.iloc[-1]-1)*100})
for n in('NIFTY500','NIFTY50'):
    z=index_px(n).close.reindex(days).ffill(); rows.append({'version':n,'16-19':g(z[:'2019']),'20-22':g(z['2020':'2022']),'23+':g(z['2023':]),'all %/yr':g(z),'worst':(z/z.cummax()-1).min()*100,'2026':(z.iloc[-1]/z['2025-12-31']-1)*100,'since 30Sep':(z.iloc[-1]/z['2026-09-30']-1)*100})
pd.set_option('display.width',250); pd.set_option('display.max_columns',30); pd.set_option('display.max_colwidth',70); T=pd.DataFrame(rows); T.to_csv(f'{SP}/book/results_{STAGE}.csv',index=False); pickle.dump(cu,open(f'{SP}/book/curves_{STAGE}.pkl','wb')); print(T.round(1).to_string(index=False))
