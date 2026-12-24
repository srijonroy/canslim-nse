import sys; sys.path.insert(0,'canslim/studies/recheck'); from trade import *
D=load(SP:=sys.argv[1]+'/live.pkl'); days=D['days']; C=pd.DataFrame(D['C'],index=days,columns=D['syms']).where(D['traded'])
A=pd.read_parquet('data/cache/panel_close.parquet'); s=C.columns.intersection(A.columns); d=C.index.intersection(A.index); d=d[d>='2016']
print('stocks in both',len(s),'days',len(d),'only app',len(A.columns)-len(s))
a,b=(z.loc[d,s].pct_change(fill_method=None) for z in (A,C)); L=pd.DataFrame(D['liq'],index=days,columns=D['syms']).loc[d,s]; ok=a.notna()&b.notna()&L; x=(a-b).where(ok).abs()
n=ok.values.sum(); print('liquid stock-days',n,'| daily change differs by >0.5%',(x>.005).values.sum(),'>2%',(x>.02).values.sum(),'>10%',(x>.1).values.sum())
z=x.stack(); z=z[z>.1].sort_values(ascending=False); print(len(z)); print(pd.DataFrame({'app':[a.at[i] for i in z.index[:15]],'nse':[b.at[i] for i in z.index[:15]]},index=z.index[:15]).round(3).to_string())
