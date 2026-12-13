# Piste suivante : l'absorption tient-elle plus longtemps que les frais ? (horizons 30/60/240 min)
import numpy as np, pandas as pd
d=pd.read_pickle('/home/user/btc1m.pkl'); rng=np.random.default_rng(7); idx=rng.permutation(len(d)); r=np.diff(np.log(d.c.values),prepend=0.0)[idx]; d=d.iloc[idx].reset_index(drop=True); d['c']=np.exp(np.cumsum(r)); d['t']=np.sort(d.t.values); t=pd.to_datetime(d.t,unit='ms')
lc=np.log(d.c.values); v=d.v.values.astype(float); dl=2*d.tb.values-v; N=len(d)
cv=np.cumsum(v); cd=np.cumsum(dl)
def roll(cs,k): o=np.full(N,np.nan); o[k:]=cs[k:]-cs[:-k]; return o
def z(x):
    s=pd.Series(x); return ((s-s.rolling(10080,min_periods=2000).mean())/s.rolling(10080,min_periods=2000).std()).values
test=(t>='2022-01-01').values; yr=t.dt.year.values
for k in (15,60,240):
    ret=np.full(N,np.nan); ret[k:]=lc[k:]-lc[:-k]; f=z(roll(cd,k)/np.maximum(roll(cv,k),1e-9))-z(ret)
    for h in (30,60,240):
        fwd=np.full(N,np.nan); fwd[:-h]=lc[h:]-lc[:-h]
        for th in (4,5):
            pos=np.where(f>=th,1,np.where(f<=-th,-1,0)); pos[np.isnan(fwd)]=0
            keep=[];nx=-1
            for i in np.flatnonzero(pos):
                if i>=nx: keep.append(i); nx=i+h
            keep=np.array(keep); g=pos[keep]*fwd[keep]-0.0010
            a,b=~test[keep],test[keep]
            ans=' '.join(f"{y}:{g[yr[keep]==y].mean()*100:+.2f}" for y in range(2022,2027))
            print(f'abs{k:>3} -> {h:>3} min s{th} | 17-21 n={a.sum():4d} r={(g[a]>0).mean():.3f} net taker={g[a].mean()*100:+.3f}% | 22-26 n={b.sum():4d} r={(g[b]>0).mean():.3f} net={g[b].mean()*100:+.3f}% | {ans}')
