"""Step 1: earnings per share per quarter, as known on each date -> eps_ev.pkl.

Study of 2026-12-19: can the system follow every rule in the book? Result: data/research/insights/2026-12-19_by-the-book.md
Needs <folder>/d18/full.pkl (studies/hundred_percent/extract.py) and an existing <folder>/book.
usage: python canslim/studies/by_the_book/eps.py <folder>
"""
import sys,pickle; SP=sys.argv[1]
import pandas as pd,numpy as np
from canslim import data
from canslim.experiments import strict_book as sb
D=pickle.load(open(SP+'/d18/full.pkl','rb')); print({k:(type(v).__name__,list(v)[:30] if isinstance(v,dict) and len(v)<60 else getattr(v,'shape',None)) for k,v in D.items()})
fund=data.fundamentals(); ev=sb.eps_events(fund); pickle.dump(ev,open(SP+'/book/eps_ev.pkl','wb')); print(len(ev),'stocks;',list(next(iter(ev.values())).columns))
