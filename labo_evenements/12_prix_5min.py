from commun import DEPOT, UNION
import sys,os,re,io,zipfile,numpy as np,pandas as pd
from labo_union import donnees as D, specialistes as S
from concurrent.futures import ThreadPoolExecutor
V={}
for f in os.listdir(UNION+'/4h'):
    s=f[:-4]
    if s in S.HORS: continue
    d=pd.read_pickle(UNION+'/4h/'+f)
    if d is None or len(d)<6*60: continue
    we=d.index.dayofweek>=5
    if d.volume[we].mean()<.4*d.volume[~we].mean(): continue
    V[s]=d.volume
idx=pd.date_range('2020-01-01','2026-11-30 20:00',freq='4h',tz='UTC')
V=pd.DataFrame(V).reindex(idx);med=V.rolling(180,min_periods=180).median();U={}
for m in pd.date_range('2020-07-01','2026-11-01',freq='MS',tz='UTC'):
    i=idx.get_loc(m)-1
    U[m]=list(med.iloc[i][V.iloc[i].notna()].nlargest(50).index)
pd.to_pickle(U,'univ50.pkl')
last={}
for m,l in U.items():
    for s in l: last[s]=m
print(len(last),'cryptos',flush=True)
os.makedirs('k5',exist_ok=True)
def un(s):
    p=f'k5/{s}.pkl'
    if os.path.exists(p): return 1
    try:
        cl=[c for c in D._cles(f'data/futures/um/monthly/klines/{s}/5m/','2020-01') if c[-11:-4]<=last[s].strftime('%Y-%m')]
        t=D._assembler([D._zip(c) for c in cl]); t[[1,4,7]].astype('float32').set_axis(['o','c','v'],axis=1).to_pickle(p)
        return 1
    except Exception as e: print(s,repr(e)[:100],flush=True); return 0
with ThreadPoolExecutor(20) as ex: print(sum(ex.map(un,last)))
