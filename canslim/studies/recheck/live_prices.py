"""Which live stocks have wrong price history in the app, and did they reach a list or portfolio? + live picks against the rebuild's own picks"""
import sys,sqlite3; sys.path.insert(0,'canslim/studies/recheck'); from trade import *
D=load(sys.argv[1]); days=D['days']; C=pd.DataFrame(D['C'],index=days,columns=D['syms']); A=pd.read_parquet('data/cache/panel_close.parquet').ffill(); c=sqlite3.connect(f'file:{sys.argv[2]}?mode=ro',uri=True)
s=C.columns.intersection(A.columns); d=pd.Timestamp('2026-12-22'); L=pd.Series(D['liq'][days.get_loc(d)],index=D['syms'])[s]; i=A.index.get_loc(d); j=days.get_loc(d); bad={}
for k in (21,63,126,189,252): 
    x=(A[s].iloc[i]/A[s].loc[days[j-k]])/(C[s].iloc[j]/C[s].iloc[j-k])-1; 
    for t in x.index[(x.abs()>.05)&L]: bad.setdefault(t,{})[k]=round(float(x[t])*100)
print('liquid stocks on 22 Dec whose past return is wrong by 5%+ in the app (% error by look-back):',len(bad)); 
R=pd.read_sql("select symbol,rs,n_fail,failed from snapshot where date='2026-12-22'",c).set_index('symbol'); true=pd.Series(D['rk'][j]*99,index=D['syms'])
for t,v in bad.items(): print(f"  {t:12s} {v} | RS app {R.rs.get(t,np.nan):.0f} true {true[t]:.0f} | fails {R.n_fail.get(t)} : {R.failed.get(t)}")
if bad:
    q=','.join(f"'{t}'" for t in bad)
    for t in ('picks','paper_trades','gapgold_trades','momgold_picks','momgold_trades','gap_signals'):
        r=pd.read_sql(f"select * from {t} where symbol in ({q})",c); print(t,len(r), r.groupby(['symbol']+(['list'] if 'list' in r else [])).size().to_dict() if len(r) else '')
S=pd.read_sql("select date,symbol from snapshot where n_fail=0 and date>='2026-09-30'",c); a=b=o=0; X={};Y={}
for e,g in S.groupby('date'):
    m={D['syms'][z] for z in D['passing'][days.get_loc(pd.Timestamp(e))]}; g=set(g.symbol); a+=len(g&m); b+=len(g-m); o+=len(m-g)
    for t in g-m: X[t]=X.get(t,0)+1
    for t in m-g: Y[t]=Y.get(t,0)+1
print(f'passing the rules, 57 scans: both {a}, only app {b}, only rebuild {o}'); print('only app',sorted(X.items(),key=lambda z:-z[1])[:10]); print('only rebuild',sorted(Y.items(),key=lambda z:-z[1])[:10])
