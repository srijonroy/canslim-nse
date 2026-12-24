import sys,pickle; SP=sys.argv[1]
import numpy as np,pandas as pd
sc,eq,T=pickle.load(open(SP+'/chk/app.pkl','rb')); b,e2,T2,_=pickle.load(open(SP+'/chk/fresh.pkl','rb')); b=b.reindex(sc.index); cols=sc.columns.union(b.columns); A=sc.reindex(columns=cols).notna(); B=b.reindex(columns=cols).notna()
print('same index',sc.index.equals(b.index),'app picks',int(A.values.sum()),'fresh',int(B.values.sum()),'both',int((A&B).values.sum()))
y=A.index.year; print(pd.DataFrame({'app only':(A&~B).sum(axis=1).groupby(y).sum(),'fresh only':(B&~A).sum(axis=1).groupby(y).sum(),'both':(A&B).sum(axis=1).groupby(y).sum()}).T.to_string())
for n,M in(('app only',A&~B),('fresh only',B&~A)):
    s=M.sum().sort_values(ascending=False).head(14); print(n,{k:(int(v),str(M.index[M[k]][0])[:10],str(M.index[M[k]][-1])[:10]) for k,v in s.items()})
print('CUPID app',A.CUPID.sum(),'fresh',B.CUPID.sum())
