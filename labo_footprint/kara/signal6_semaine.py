# Signal 6 de Kara : retour sur la zone de valeur (VAH/VAL 70 %) de la semaine précédente + absorption -> retournement.
import sys, numpy as np, pandas as pd, numba as nb
d=pd.read_pickle('/home/user/btc1m.pkl')
MODE=sys.argv[1]
if MODE=='melange':
    rng=np.random.default_rng(3); idx=rng.permutation(len(d))
    r=np.diff(np.log(d.c.values),prepend=np.log(d.c.values[0]))[idx]; rh=np.log(d.h.values/d.c.values)[idx]; rl=np.log(d.l.values/d.c.values)[idx]
    d=d.iloc[idx].reset_index(drop=True); lc=np.log(d.c.iloc[0])+np.cumsum(r); d['c']=np.exp(lc); d['h']=np.exp(lc+rh); d['l']=np.exp(lc+rl)
    d['t']=np.sort(d.t.values)
t=d.t.values; c=d.c.values; h=d.h.values; l=d.l.values; v=d.v.values.astype(float); dl=2*d.tb.values-v; N=len(d)
# Profil de volume par semaine (lundi 00 h UTC), cases de 0,1 % ; zone de valeur 70 % autour du POC
wk=((t//1000//86400)+3)//7
VAH=np.full(N,np.nan); VAL=np.full(N,np.nan); POC=np.full(N,np.nan)
semaines=np.unique(wk); prev=None
for w in semaines:
    m=np.flatnonzero(wk==w)
    if prev is not None:
        VAH[m],VAL[m],POC[m]=prev
    lp=np.log(c[m]); b=np.floor(lp/0.001).astype(int); vol=np.bincount(b-b.min(),weights=v[m])
    p=vol.argmax(); lo=hi=p; tot=vol.sum(); s=vol[p]
    while s<0.7*tot:
        a=vol[lo-1] if lo>0 else -1; bb=vol[hi+1] if hi<len(vol)-1 else -1
        if a>=bb: lo-=1; s+=a
        else: hi+=1; s+=bb
    base=b.min()
    prev=(np.exp((base+hi+1)*0.001),np.exp((base+lo)*0.001),np.exp((base+p+0.5)*0.001))
cs=np.cumsum(dl); cvv=np.cumsum(v)
imb=np.full(N,np.nan); imb[60:]=(cs[60:]-cs[:-60])/np.maximum(cvv[60:]-cvv[:-60],1e-9)
s=pd.Series(imb); zimb=((s-s.rolling(10080,min_periods=2000).mean())/s.rolling(10080,min_periods=2000).std()).values
H60=pd.Series(h).rolling(60).max().values; L60=pd.Series(l).rolling(60).min().values
@nb.njit(cache=True)
def run(t,c,h,l,VAH,VAL,H60,L60,zimb,rally,thr,R,frais):
    N=len(c); out=np.zeros((N,4)); m=0; i=61
    while i<N-1:
        sens=0
        for L in (VAL[i],VAH[i]):
            if np.isnan(L) or np.isnan(zimb[i]): continue
            # vente : forte hausse en 1 h qui vient buter sur le niveau par en dessous, acheteurs absorbés
            if c[i-60]<=L*(1-rally) and H60[i]>=L*0.999 and c[i]<L and zimb[i]>=thr and h[i]<H60[i]:
                sens=-1; e=c[i]; stop=H60[i]*1.0005; tgt=e-R*(stop-e); break
            if c[i-60]>=L*(1+rally) and L60[i]<=L*1.001 and c[i]>L and zimb[i]<=-thr and l[i]>L60[i]:
                sens=1; e=c[i]; stop=L60[i]*0.9995; tgt=e+R*(e-stop); break
        if sens==0: i+=1; continue
        risk=abs(e-stop)/e; res=0.0; j=i+1
        while j<N:
            if t[j]-t[i]>3*86400000: res=sens*(c[j-1]/e-1); break
            if sens==1:
                if l[j]<=stop: res=stop/e-1; break
                if h[j]>=tgt: res=tgt/e-1; break
            else:
                if h[j]>=stop: res=1-stop/e; break
                if l[j]<=tgt: res=1-tgt/e; break
            j+=1
        out[m,0]=t[i]; out[m,1]=sens; out[m,2]=res; out[m,3]=risk; m+=1
        i=j+1
    return out[:m]
rows=[]
for rally in (0.01,0.015,0.025):
    for thr in (0.0,1.5,2.5):
        for R in (2.0,4.0,8.0):
            o=run(t,c,h,l,VAH,VAL,H60,L60,zimb,rally,thr,R,0.001)
            for x in o: rows.append((rally,thr,R,x[0],x[1],x[2],x[3]))
D=pd.DataFrame(rows,columns=['hausse','absorption','R','t','sens','res','risque'])
D['net']=D.res-0.0010; D['periode']=np.where(D.t<pd.Timestamp('2022-01-01').value//10**6,'2017-21','2022-26')
G=D.groupby(['hausse','absorption','R','periode']).agg(n=('net','size'),reussite=('net',lambda x:(x>0).mean()),
  net_pct=('net',lambda x:x.mean()*100),R_net=('net',lambda x:0),risque_pct=('risque',lambda x:x.mean()*100)).unstack('periode')
G=G.drop(columns='R_net')
D.to_pickle(f'/home/user/k6/trades_{MODE}.pkl')
print(G.round(3).to_string())
