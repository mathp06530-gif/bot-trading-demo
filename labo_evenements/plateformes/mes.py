from commun import ANCIEN, ICI, UNION
import sys,os,numpy as np,pandas as pd
from labo_union import donnees as D
from concurrent.futures import ThreadPoolExecutor
T=pd.read_pickle('table.pkl');M=pd.read_pickle('m1.pkl')
T['t']=[(M[r.sym].index[(M[r.sym].index>=r.t)&(M[r.sym].volume>0)][0] if r.type=='ouverture_contrat' and r.sym in M and (M[r.sym].index>=r.t).any() else r.t) for r in T.itertuples()]
with ThreadPoolExecutor(12) as ex: F=dict(zip(T.sym.unique(),ex.map(D.financement,T.sym.unique())))
B=M['BTCUSDT'].open
H=[5,15,60,240,1440]
def mesure(r,dec=pd.Timedelta(0)):
    m=M.get(r.sym)
    if m is None: return []
    m=m[m.volume.cumsum()>0]; vl=m.index[m.volume>0]
    if len(vl)==0: return []
    m=m[:vl[-1]]; t0=(r.t+dec).floor('min')
    o=m.open; out=[]
    def px(s,t):
        i=s.index.searchsorted(t); return (s.iloc[i],s.index[i]) if i<len(s) and s.index[i]-t<=pd.Timedelta('3min') else (np.nan,t)
    ref,_=px(o,t0)
    if not ref==ref: return []
    pre={k:np.log(ref/px(o,t0-pd.Timedelta(minutes=n))[0]) for k,n in(('p5',5),('p60',60),('p360',360))}
    w=m[t0-pd.Timedelta('6h'):t0]; 
    vol=np.log(w.close).diff().std(); qv=np.log(w.volume.sum()+1)
    f=F[r.sym]
    for dl in(1,2,5,15):
        te=t0+pd.Timedelta(minutes=dl); e,_=px(o,te)
        if not e==e: continue
        s=m[t0:te-pd.Timedelta('1min')]
        d=dict(type=r.type,t=r.t,sym=r.sym,tok=r.tok,age=r.age,delai=dl,reac=np.log(e/ref),vol=vol,qv=qv,
               flux=(2*s.achats.sum()/max(s.volume.sum(),1)-1),choc=np.log(s.volume.sum()/dl+1)-qv+np.log(360),**pre,
               btc=np.log(px(B,t0)[0]/px(B,t0-pd.Timedelta('6h'))[0]))
        for h in H:
            x,tx=px(o,te+pd.Timedelta(minutes=h))
            if not x==x:
                if te+pd.Timedelta(minutes=h)>m.index[-1]: x,tx=m.close.iloc[-1],m.index[-1]
                else: continue
            if tx<=te: continue
            d[f'r{h}']=x/e-1-(f[(f.index>te)&(f.index<=tx)].sum() if len(f) else 0)
            d[f'b{h}']=px(B,te+pd.Timedelta(minutes=h))[0]/px(B,te)[0]-1
            g=m[te:tx-pd.Timedelta('1min')]; d[f'hi{h}']=g.high.max()/e-1; d[f'lo{h}']=g.low.min()/e-1
        out.append(d)
    return out
X=pd.DataFrame(sum((mesure(r) for r in T.itertuples()),[]));X.to_pickle('X.pkl')
C=pd.DataFrame(sum((mesure(r,-pd.Timedelta('24h')) for r in T.itertuples()),[]));C.to_pickle('C.pkl')
