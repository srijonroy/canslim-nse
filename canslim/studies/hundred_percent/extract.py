"""Step 1: research data for every liquid stock -> <folder>/full.pkl (about 430 MB; use a scratch folder).

Study of 2026-12-19: can the system make 100% a year? Result: data/research/insights/2026-12-19_hundred-percent.md
usage (from the project folder, PYTHONPATH = project folder): python canslim/studies/hundred_percent/extract.py <folder>
"""
import sys,pickle,json,numpy as np,pandas as pd,time
from canslim.exp import Ctx
t=time.time(); ctx=Ctx(daily=True); L=ctx.lab; sc=ctx.score
a='2015-06-01'; U=L.U.loc[a:]; keep=U.columns[U.any()]
f=lambda x:x.reindex(columns=keep).loc[a:].astype('float32')
out={'S':{k:f(v) for k,v in L.S.items()},'U':U[keep],'has_f':L.has_f.loc[a:,:].reindex(columns=keep).fillna(False).astype(bool),
 'P':{k:L.P[k].reindex(columns=keep).loc['2014-01-01':].astype('float64' if k in('open','close') else 'float32') for k in('open','high','low','close','volume')},
 'score':f(sc),'ms':L.ms,'ind':L.ind,'cfg':ctx.final['cfg'],'rules':ctx.rules,'ev':{s:L.fund[s]['q'].known.dropna() for s in keep if s in L.fund}}
pickle.dump(out,open(sys.argv[1]+'/full.pkl','wb'),protocol=5); print(len(keep),'stocks',U.index[-1],list(out['S']),round(time.time()-t),'s')
