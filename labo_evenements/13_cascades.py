"""Liquidations en cascade : chute (ou envolee) brutale + volume enorme sur 15 min ; pari contre le mouvement ou avec.
Choix <= 2023, examen 2024-11/2026. Univers : top 50 du mois, disparues comprises."""
from commun import DEPOT, UNION
import pandas as pd,numpy as np,os
U=pd.read_pickle('univ50.pkl');uni={}
for m,l in U.items():
    for s in l: uni.setdefault(s,set()).add((m.year,m.month))
L=[]
for f in sorted(os.listdir('k5')):
    s=f[:-4]
    try:d=pd.read_pickle('k5/'+f).astype(float)
    except Exception: continue
    d=d.reindex(pd.date_range(d.index[0],d.index[-1],freq='5min'));d=d[:d.index[d.v>0][-1]]
    lc=np.log(d.c);r=lc.diff();sd=r.rolling(2016,min_periods=1500).std().shift(3)
    z=(lc-lc.shift(3))/(sd*3**.5); vm=d.v.rolling(2016,min_periods=1500).mean().shift(3); k=d.v.rolling(3).sum()/(3*vm)
    o=d.o
    c=np.flatnonzero((z.abs()>=6)&(k>=5)&(d.v>0)); lib=-1
    for i in c:
        if i<lib or i+1+1+288>=len(d): continue
        t=d.index[i]
        if (t.year,t.month) not in uni[s]: continue
        lib=i+48
        q=dict(sym=s,t=t+pd.Timedelta('5min'),z=z.iloc[i],k=k.iloc[i],mv=lc.iloc[i]-lc.iloc[i-3],p24=lc.iloc[i]-lc.iloc[i-288],sd=sd.iloc[i])
        for dl in(0,1):   # entree a l'ouverture suivante, ou 5 min apres
            e=o.iloc[i+1+dl]
            for n,h in((15,3),(60,12),(240,48),(1440,287)): q[f'd{dl}h{n}']=o.iloc[min(i+1+dl+h,len(d)-1)]/e-1
        L.append(q)
E=pd.DataFrame(L).sort_values('t').reset_index(drop=True);E.to_pickle('casc.pkl');print(len(E),E.sym.nunique())
b=pd.read_pickle('k5/BTCUSDT.pkl') if os.path.exists('k5/BTCUSDT.pkl') else None
def st(x):
    j=x.groupby(x.index.floor('D')).mean();return f'n{len(x):5d}/{len(j):4d}j {(x>0).mean()*100:3.0f}% net {(j.mean()-.002)*100:+5.2f}/jour t{(j.mean()-.002)/j.std()*len(j)**.5:+4.1f}'
E=E.set_index('t')
for nom,per in(('CHOIX',E.index<'2024-01-01'),('EXAMEN',E.index>='2024-01-01')):
  print(nom)
  for sens in(-1,1):
    for zz,kk in((6,5),(10,10),(15,20)):
      g=E[per&(np.sign(E.z)==sens)&(E.z.abs()>=zz)&(E.k>=kk)]
      print(' chute ' if sens<0 else ' envol ',zz,kk,' | '.join(f'{h}: '+st(-sens*g[f'd1h{h}'].dropna()) for h in(15,60,240,1440)))
