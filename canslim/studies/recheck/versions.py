import sys; sys.path.insert(0,'canslim/studies/recheck'); from trade import *
D=load(sys.argv[1]); R={}
for k,g,p in(('A our system',0,0),('B + gold',1,0),('C + gap-ups',0,1),('D + both',1,1)): R[k]=stats(run(D,gold=bool(g),gaps=bool(p)))
n=pd.Series(D['n5'],index=D['days']).ffill()['2016-01-01':'2026-12-18']; R['Nifty 500']=stats(n)
print(pd.DataFrame(R).T.round(1).to_string())
