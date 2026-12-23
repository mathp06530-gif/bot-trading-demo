from commun import ANCIEN, ICI, UNION
import sys,os,pandas as pd
from labo_union import donnees as D
from concurrent.futures import ThreadPoolExecutor
T=pd.read_pickle('table.pkl')
def j(a):
    s,d=a
    try:
        t=D._zip(f'data/futures/um/daily/klines/{s}/1m/{s}-1m-{d}.zip')
        return None if t is None else t[[1,2,3,4,7,10,8]].astype(float).set_axis(D.COLS,axis=1)
    except Exception as e: return None
out={}
need=sorted({(r.sym,(r.t+pd.Timedelta(days=k)).strftime('%Y-%m-%d')) for r in T.itertuples() for k in(-1,0,1,2)}|{('BTCUSDT',(r.t+pd.Timedelta(days=k)).strftime('%Y-%m-%d')) for r in T.itertuples() for k in(-1,0,1,2)})
print(len(need),flush=True)
with ThreadPoolExecutor(20) as ex:
    for a,d in zip(need,ex.map(j,need)):
        if d is not None: out.setdefault(a[0],[]).append(d)
out={s:pd.concat(v).sort_index() for s,v in out.items()}
out={s:v[~v.index.duplicated()] for s,v in out.items()}
pd.to_pickle(out,'m1.pkl');print(len(out))
