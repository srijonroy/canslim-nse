"""Fewer slots and borrowed money. Needs <folder>/slim.pkl: score, O, C, V, L, ms, ind, cfg of the stocks that ever qualify.

Study of 2026-12-19: can the system make 100% a year? Result: data/research/insights/2026-12-19_hundred-percent.md
usage (from the project folder, PYTHONPATH = project folder): python canslim/studies/hundred_percent/levers.py <folder>
"""
import sys,pickle,pandas as pd,numpy as np
from concurrent.futures import ProcessPoolExecutor
from canslim import portfolio as pf
D=None
def init(p):
    global D; D=pickle.load(open(p,'rb'))
def job(a):
    n,o=a; r=pf.simulate(D['score'],D['O'],D['C'],pf.Config(**{**D['cfg'],'cash_yield':0.0,**o}),D['ms'],D['ind'],start='2016-01-01',end=None,V=D['V'],L=D['L']); return n,r.equity,r.exposure
def row(n,e):
    y=e.groupby(e.index.year).last(); y=pd.concat([pd.Series([e.iloc[0]],index=[2015]),y]).pct_change().dropna()*100
    c=lambda z:((z.iloc[-1]/z.iloc[0])**(365.25/(z.index[-1]-z.index[0]).days)-1)*100
    return {'variant':n,'16-22':c(e[:'2022']),'23+':c(e['2023':]),'all':c(e),'DD':(e/e.cummax()-1).min()*100,'yrs>100':(y>=100).sum(),**{str(k)[2:]:v for k,v in y.items()}}
if __name__=='__main__':
    p=sys.argv[1]+'/slim.pkl'; J=[(f'{n} slots',dict(n=n)) for n in(10,5,4,3,2,1)]
    with ProcessPoolExecutor(4,initializer=init,initargs=(p,)) as ex: R=list(ex.map(job,J))
    rows=[row(n,e) for n,e,x in R]
    for n,e,x in R:
        if n in('10 slots','5 slots','3 slots'):
            for L in(1.5,2,3): rows.append(row(f'{n}, {L}x borrowed at 12%',(1+(e.pct_change().fillna(0)*L-(L-1)*x.shift().fillna(0)*.12/252)).clip(lower=0).cumprod()))
    pd.set_option('display.width',250); pd.set_option('display.max_columns',30); print(pd.DataFrame(rows).round(0).to_string(index=False))
