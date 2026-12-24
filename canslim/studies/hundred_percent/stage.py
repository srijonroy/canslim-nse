"""Step 3: one change at a time, then combinations of what helped in both 2016-19 and 2020-22.

Study of 2026-12-19: can the system make 100% a year? Result: data/research/insights/2026-12-19_hundred-percent.md
usage (from the project folder, PYTHONPATH = project folder): python canslim/studies/hundred_percent/stage.py <folder>
"""
import sys; SP=sys.argv[1]; sys.path.insert(0,__file__.replace('\\','/').rsplit('/',1)[0])
import itertools,numpy as np,pandas as pd,pickle
from concurrent.futures import ProcessPoolExecutor
import lab
def init(): lab.load(SP)
POND={'book':{},'ROE 15':dict(roe=15),'ROE 12':dict(roe=12),'no ROE rule':dict(roe=None),'no 3y rule':dict(cagr3=None),'ROE 12, no 3y rule':dict(roe=12,cagr3=None),'no ROE, no 3y':dict(roe=None,cagr3=None),
 'no ROE/3y, profit +50%':dict(roe=None,cagr3=None,np_yoy=50),'no ROE/3y, profit +50%, RS 90':dict(roe=None,cagr3=None,np_yoy=50,rs=.9),'book, RS 90':dict(rs=.9)}
def hold(h):
    G=lab.G; C,m=G['C'],G['ma']
    if h=='live': return None
    if h=='pool only': return 'pool'
    if h=='RS 70, 25% off high': return dict(rs=.70,prox=.75)
    if h=='RS 60, 30% off high, no trend': return dict(rs=.60,prox=.70,trend=False)
    if h=='same, profit still growing': return dict(rs=.60,prox=.70,trend=False,np_yoy=0,sales=None,npm=False,cagr3=None,roe=None)
    if h.startswith('above'): return np.nan_to_num(C,nan=1e12)>=np.nan_to_num(m[int(h.split()[1])],nan=0)
def job(a):
    nm,p,h,kw=a; G=lab.G; sc=lab.score(**POND[p]); H=hold(h)
    if isinstance(H,str): H=sc==sc
    elif isinstance(H,dict):
        o={**POND[p],**H}; H=lab.mask(**o)
    kw=dict(kw)
    if kw.get('ep'): kw['ep']=G['ep']
    else: kw.pop('ep',None)
    return lab.st(lab.sim(sc,H,**kw),nm)
HOLDS=['RS 70, 25% off high','RS 60, 30% off high, no trend','same, profit still growing','above 50','above 100','above 200']
if __name__=='__main__':
    pd.set_option('display.width',260); pd.set_option('display.max_columns',40); pd.set_option('display.max_colwidth',70); pd.set_option('display.max_rows',300)
    init(); from canslim import portfolio as pf; D=pickle.load(open(SP+'/full.pkl','rb')); P=D['P']
    b=pf.simulate(D['score'].loc['2016':],P['open'],P['close'],pf.Config(**{**D['cfg'],'cash_yield':0.0}),D['ms'],D['ind'],start='2016-01-01',end=None,V=P['volume'],L=P['low']).equity
    e=lab.sim(lab.G['score0']); e2=lab.sim(lab.score()); gap=((e/e.iloc[0])/(b/b.iloc[0])-1).abs().max(); g2=(e2/e-1).abs().max(); print('CHECK vs backtest simulator: max gap',gap,'| my pool rule vs stored pool',g2); del D,P
    assert gap<1e-6 and g2<1e-6,'base does not match'
    J=[('LIVE','book','live',{})]+[(f'pond: {p}',p,'live',{}) for p in POND if p!='book']+[(f'hold: {h}','book',h,{}) for h in HOLDS]+[(f'hold: {h}, no stop','book',h,dict(stop=0)) for h in HOLDS[:3]]
    J+=[('gap-ups in idle slots','book','live',dict(ep=1)),('gap-ups, no yield','book','live',dict(ep=1,bump=False)),('gap-ups, uptrend only','book','live',dict(ep=1,ep_mkt=True)),('trail 20%','book','live',dict(trail=.2)),('7 slots','book','live',dict(n=7)),('5 slots','book','live',dict(n=5)),('fund','book','live',dict(fund=True))]
    with ProcessPoolExecutor(4,initializer=init) as ex:
        R=pd.DataFrame(list(ex.map(job,J))); print('\nSTAGE 1: one change at a time'); print(R.round(1).to_string(index=False))
        L=R.iloc[0]; ok=R[(R['16-19']>L['16-19'])&(R['20-22']>L['20-22'])&(R.index>0)]; print('\nhigher return in BOTH 2016-19 and 2020-22:',list(ok.variant))
        ps=['book']+[p for p in POND if f'pond: {p}' in set(ok.variant)]; hs=['live']+[h for h in HOLDS if f'hold: {h}' in set(ok.variant)]
        eps=[{}]+[k for n,k in(('gap-ups in idle slots',dict(ep=1)),('gap-ups, uptrend only',dict(ep=1,ep_mkt=True))) if n in set(ok.variant)]
        K=[(f"{p} | {h} | {'gaps' if e else '-'}{' uptrend' if e.get('ep_mkt') else ''} | {n} slots | {'fund' if f else 'cash'}",p,h,dict(**e,n=n,fund=f)) for p in ps for h in hs for e in eps for n in(10,5) for f in(False,True)]
        Z=pd.DataFrame(list(ex.map(job,K))); Z['16-22']=((1+Z['16-19']/100)**4*(1+Z['20-22']/100)**3)**(1/7)*100-100; Z.to_pickle(SP+'/stage2.pkl')
        print(f'\nSTAGE 2: {len(Z)} combinations, best 25 by 2016-22 return (2023+ not used to choose)'); print(Z.sort_values('16-22',ascending=False).head(25).round(1).to_string(index=False))
        print('\nall combos: median/ max 23+',Z['23+'].median(),Z['23+'].max(),'| correlation 16-22 vs 23+ return',Z['16-22'].corr(Z['23+'],method='spearman'))
