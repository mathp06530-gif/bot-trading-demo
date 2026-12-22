from commun import DEPOT, UNION
import pandas as pd,numpy as np
X=pd.read_pickle('X.pkl');C=pd.read_pickle('C.pkl');F=.003
dev=X.t<pd.Timestamp('2025-01-01',tz='UTC')
print('evenements',X[X.delai==1].groupby('type').size().to_dict())
for ty,g in X[dev].groupby('type'):
    for dl in(1,2,5,15):
        s=f'{ty:19s} +{dl:2d}min '
        for h in(5,15,60,240,1440):
            r=g[g.delai==dl].groupby('t')[f'r{h}'].mean().dropna()
            s+=f'| {h}: n{len(r)} hausse {(r>0).mean()*100:3.0f}% moy {r.mean()*100:+5.2f} med {r.median()*100:+5.2f} '
        print(s)
