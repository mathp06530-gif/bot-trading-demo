# Contrôle : l'"absorption" n'est-elle qu'un rebond de prix ? On compare avec le prix seul.
import numpy as np, pandas as pd
d=pd.read_pickle('/home/user/btc1m.pkl'); t=pd.to_datetime(d.t,unit='ms')
lc=np.log(d.c.values); v=d.v.values.astype(float); dl=2*d.tb.values-v; N=len(d)
cv=np.cumsum(v); cd=np.cumsum(dl)
def roll(cs,k): o=np.full(N,np.nan); o[k:]=cs[k:]-cs[:-k]; return o
def z(x):
    s=pd.Series(x); return ((s-s.rolling(10080,min_periods=2000).mean())/s.rolling(10080,min_periods=2000).std()).values
test=(t>='2022-01-01').values
for k,h in ((5,5),(60,15)):
    ret=np.full(N,np.nan); ret[k:]=lc[k:]-lc[:-k]; zi=z(roll(cd,k)/np.maximum(roll(cv,k),1e-9)); zr=z(ret)
    fwd=np.full(N,np.nan); fwd[:-h]=lc[h:]-lc[:-h]
    for nom,f in ((f'absorption {k}',zi-zr),(f'prix seul (rebond) {k}',-zr*2),(f'delta seul {k}',zi*2)):
        for th in (4,5):
            pos=np.where(f>=th,1,np.where(f<=-th,-1,0)); pos[np.isnan(fwd)]=0
            keep=[];nx=-1
            for i in np.flatnonzero(pos):
                if i>=nx: keep.append(i); nx=i+h
            keep=np.array(keep); g=pos[keep]*fwd[keep]
            for part,m in (('2017-21',~test[keep]),('2022-26',test[keep])):
                print(f'{h:>2} min | {nom:<22} seuil {th} | {part}: n={m.sum():5d} réussite={(g[m]>0).mean():.3f} brut={g[m].mean()*100:+.4f}%')
