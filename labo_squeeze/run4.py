import sys; sys.path.insert(0,".")
from run2 import *
B=dict(persist=24,use_oi=False,use_fund=False,use_rng=False,r4hi=1)
for a in [None,("vwap",),("cvd",),("oi",),("vwap","cvd","oi")]:
    go(f"large 451 trades, alertes={a}",alerts=a,**B)
A=dict(persist=24,use_rng=False,r4lo=.03,r4hi=1,oilo=.02,oihi=10,fund=.0002)
for a in [None,("vwap","cvd","oi")]:
    go(f"assoupli f>.02 OI>2, alertes={a}",alerts=a,**A)
