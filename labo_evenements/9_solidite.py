from commun import DEPOT, UNION
import pandas as pd,numpy as np
X=pd.read_pickle('X.pkl');d0=pd.Timestamp('2025-01-01',tz='UTC')
c=X[X.type=='ouverture_coinbase']
print('COINBASE 15 min selon retard, brut puis net')
for dl in(1,2,5,15):
    for n,m in(('choix',c.t<d0),('exam',c.t>=d0)):
        r=c[m&(c.delai==dl)].groupby('t').r15.mean().dropna(); s=r.sort_values()
        print(dl,n,len(r),f'hausse {(r>0).mean()*100:.0f}% brut {r.mean()*100:+.2f} sans 5 meilleurs {s[:-5].mean()*100:+.2f} med {r.median()*100:+.2f} net0.1 {(r.mean()-.001)*100:+.2f} net0.5 {(r.mean()-.005)*100:+.2f}')
e=c[(c.t>=d0)&(c.delai==1)]; print(e.nlargest(8,'r15')[['t','sym','r15','reac','p60','age']].to_string()); print(e.r15.groupby(e.t.dt.quarter+10*e.t.dt.year).agg(['size','mean']))
e=e.sort_values('t');print('exam 1re moitie/2e',e.r15[:len(e)//2].mean(),e.r15[len(e)//2:].mean())
print('UPBIT vente, stops (glissement 1% au stop)')
u=X[(X.type=='ouverture_upbit')&(X.delai==5)]
for h in(240,1440):
  for sl in(.05,.1,.2,.3,9):
    s=''
    for m in(u.t<d0,u.t>=d0):
        g=u[m].dropna(subset=[f'r{h}']); r=np.where(g[f'hi{h}']>=sl,-sl-.01,-g[f'r{h}'])-.003; s+=f' | {len(g)} {(r>0).mean()*100:.0f}% {r.mean()*100:+.2f} pire {r.min()*100:.0f}'
    print(h,sl,s)
# temoin : memes cryptos, dates au hasard (4 h)
rng=np.random.default_rng(1)
for ty,k in(('ouverture_upbit',1),('ouverture_upbit',6),('surveillance',6),('retrait_spot',1)):
    a=[]
    for r in X[(X.type==ty)&(X.delai==5)&(X.t>=d0)].itertuples():
        x=pd.read_pickle(f'{UNION}/4h/{r.sym}.pkl');x=x[(x.volume>0)&(x.index<r.t+pd.Timedelta('90D'))&(x.index>r.t-pd.Timedelta('90D'))].close.values
        if len(x)>20: i=rng.integers(0,len(x)-k,200); a.append((x[i+k]/x[i]-1<0).mean())
    print('temoin baisse',ty,k*4,'h',round(np.mean(a)*100,1))
