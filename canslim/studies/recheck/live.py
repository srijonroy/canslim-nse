"""V5: the live portfolios from the stored scans, NSE official prices, own simulator."""
import sys,sqlite3; sys.path.insert(0,'canslim/studies/recheck'); from trade import *
D=load(sys.argv[1]); c=sqlite3.connect(f'file:{sys.argv[2]}?mode=ro',uri=True); at={s:j for j,s in enumerate(D['syms'])}; days=D['days']
S=pd.read_sql("select date,symbol,sys_rank,n_fail,industry from snapshot where date>='2026-09-30'",c); mk=dict(c.execute('select date,state from market')); n=len(days)
P=[[] for _ in range(n)]; up=np.zeros(n,bool); miss=set(); names=sorted(S.industry.dropna().unique()); ind=[-1]*len(at); scans=sorted(S.date.unique()); noday=[d for d in scans if pd.Timestamp(d) not in days]
for s,g in zip(S.symbol,S.industry):
    if s in at and isinstance(g,str): ind[at[s]]=names.index(g)
for d,g in S[S.n_fail==0].groupby('date'):
    i=days.searchsorted(pd.Timestamp(d)); g=g.sort_values('sys_rank'); miss|={s for s in g.symbol if s not in at}; P[i]=[at[s] for s in g.symbol if s in at]
for d in scans: up[days.searchsorted(pd.Timestamp(d))]=mk.get(d) in('CONFIRMED_UPTREND','UPTREND_UNDER_PRESSURE')
G={}
for d,s in c.execute('select date,symbol from gap_signals where found=date order by date,rs desc,symbol'):
    if s in at: G.setdefault(days.searchsorted(pd.Timestamp(d)),[]).append(at[s])
inscan=set(pd.to_datetime(scans)); print('scans',len(scans),'not in my days',noday,'| my days without a scan',[f'{d:%d %b}' for d in days if d>=pd.Timestamp('2026-09-30') and d not in inscan and d<=pd.Timestamp(scans[-1])],'| listed but no NSE price',miss)
X={**D,'passing':P,'up':up,'gaps':G,'ind':ind}; end=scans[-1]
for name,t,g,q in(('our system','paper',0,0),('picks + gap-ups + gold','gapgold',1,1)):
    b=[]; e=run(X,gold=bool(g),gaps=bool(q),start='2026-09-30',end=end,book=b); a=pd.read_sql(f'select date,equity from {t}_equity order by date',c); a=a[a.date<=end]
    m=(e*1e6); m.index=m.index.strftime('%Y-%m-%d'); j=a.set_index('date').equity.to_frame('app').join(m.rename('mine')).dropna(); print(name,'app',round(a.equity.iloc[-1]),'mine',round(m.iloc[-1]),'| largest gap on any day',f"{((j.app/j.mine-1).abs().max()*100):.2f}%")
    T=pd.read_sql(f'select symbol,entry_date,entry,exit_date from {t}_trades',c); B={(D['syms'][x[0]],f'{days[x[2]]:%Y-%m-%d}'):x for x in b}; A={(r.symbol,r.entry_date):r for r in T.itertuples()}
    print('  trades: app',len(A),'mine',len(B),'same',len(set(A)&set(B)),'only app',sorted(set(A)-set(B))[:6],'only mine',sorted(set(B)-set(A))[:6],'| entry price off by >0.5%:',[(k[0],round(A[k].entry,1),round(B[k][4],1)) for k in set(A)&set(B) if abs(A[k].entry/B[k][4]-1)>.005])
