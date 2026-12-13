# Labo footprint BTC : delta = 2*taker_buy - volume. Réglages choisis sur 2017-2021, jugés sur 2022-2026.
import numpy as np, pandas as pd, sys, json
d=pd.read_pickle('/home/user/btc1m.pkl')
MODE=sys.argv[1]
if MODE=='melange':
    rng=np.random.default_rng(7); idx=rng.permutation(len(d))
    r=np.diff(np.log(d.c.values),prepend=np.log(d.c.values[0]))[idx]
    d=d.iloc[idx].reset_index(drop=True); d['c']=np.exp(np.cumsum(r))*d.c.iloc[0]
    d['t']=np.sort(d.t.values)  # dates gardées dans l'ordre, contenu mélangé
t=pd.to_datetime(d.t,unit='ms'); lc=np.log(d.c.values); v=d.v.values.astype(float); dl=2*d.tb.values-v
N=len(d); cv=np.cumsum(v); cd=np.cumsum(dl)
def roll(cs,k): o=np.full(N,np.nan); o[k:]=cs[k:]-cs[:-k]; return o
W=10080 # normalisation glissante 7 jours, uniquement le passé
def z(x):
    s=pd.Series(x); m=s.rolling(W,min_periods=2000).mean(); sd=s.rolling(W,min_periods=2000).std()
    return ((s-m)/sd).values
F={}
for k in (1,3,5,15,60):
    imb=roll(cd,k)/np.maximum(roll(cv,k),1e-9); ret=np.full(N,np.nan); ret[k:]=lc[k:]-lc[:-k]
    F[f'imbalance {k} min']=z(imb)
    F[f'delta brut {k} min']=z(roll(cd,k))
    F[f'absorption {k} min']=z(imb)-z(ret)   # delta fort, prix qui ne suit pas
train=(t<'2022-01-01').values; test=~train
year=t.dt.year.values
FR_M,FR_T=0.0004,0.0010  # aller-retour : futures maker / futures taker
rows=[]
for h in (5,15):
    fwd=np.full(N,np.nan); fwd[:-h]=lc[h:]-lc[:-h]
    for name,f in F.items():
        for thr in (2,3,4,5):
            for sens in (1,-1):
                pos=np.where(f>=thr,sens,np.where(f<=-thr,-sens,0)); pos[np.isnan(fwd)]=0
                sig=np.flatnonzero(pos)
                # trades sans chevauchement : 1 position à la fois, durée h
                keep=[]; nxt=-1
                for i in sig:
                    if i>=nxt: keep.append(i); nxt=i+h
                keep=np.array(keep,dtype=int)
                if len(keep)==0: continue
                g=pos[keep]*fwd[keep]
                for part,m in (('train',train[keep]),('test',test[keep])):
                    gg=g[m]
                    rows.append(dict(h=h,signal=name,seuil=thr,sens='suit' if sens==1 else 'contre',part=part,n=len(gg),
                      reussite=(gg>0).mean() if len(gg) else np.nan, brut=gg.mean()*100 if len(gg) else np.nan,
                      net_maker=(gg-FR_M).mean()*100 if len(gg) else np.nan, net_taker=(gg-FR_T).mean()*100 if len(gg) else np.nan))
                # par année (test)
                for y in range(2022,2027):
                    gg=g[year[keep]==y]
                    rows.append(dict(h=h,signal=name,seuil=thr,sens='suit' if sens==1 else 'contre',part=str(y),n=len(gg),
                      reussite=(gg>0).mean() if len(gg) else np.nan, brut=gg.mean()*100 if len(gg) else np.nan,
                      net_maker=(gg-FR_M).mean()*100 if len(gg) else np.nan,net_taker=np.nan))
pd.DataFrame(rows).to_csv(f'/home/user/labo/res2_{MODE}.csv',index=False)
print('ok',len(rows))
