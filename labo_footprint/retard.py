import numpy as np, pandas as pd
d=pd.read_pickle('/home/user/btc1m.pkl'); t=pd.to_datetime(d.t,unit='ms')
lc=np.log(d.c.values); v=d.v.values.astype(float); dl=2*d.tb.values-v; N=len(d)
cv=np.cumsum(v); cd=np.cumsum(dl)
def roll(cs,k): o=np.full(N,np.nan); o[k:]=cs[k:]-cs[:-k]; return o
def z(x):
    s=pd.Series(x); return ((s-s.rolling(10080,min_periods=2000).mean())/s.rolling(10080,min_periods=2000).std()).values
k=240; ret=np.full(N,np.nan); ret[k:]=lc[k:]-lc[:-k]; f=z(roll(cd,k)/np.maximum(roll(cv,k),1e-9))-z(ret)
test=(t>='2022-01-01').values; yr=t.dt.year.values
for lag in (0,1,2,5,10):
  for h in (60,240):
    for th in (4.5,5,5.5):
        pos=np.where(f>=th,1,np.where(f<=-th,-1,0))
        keep=[];nx=-1
        for i in np.flatnonzero(pos):
            if i>=nx and i+lag+h<N: keep.append(i); nx=i+h
        keep=np.array(keep); e=keep+lag
        g=pos[keep]*(lc[e+h]-lc[e])-0.0010
        a,b=~test[keep],test[keep]
        print(f'retard {lag:>2} min h{h} s{th} | 17-21 n={a.sum()} r={(g[a]>0).mean():.3f} net={g[a].mean()*100:+.3f}% | 22-26 n={b.sum()} r={(g[b]>0).mean():.3f} net={g[b].mean()*100:+.3f}% | longs {(pos[keep][b]==1).sum()} shorts {(pos[keep][b]==-1).sum()}')
