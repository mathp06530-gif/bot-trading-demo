from commun import ANCIEN, ICI, UNION
import pandas as pd,sys
X=pd.read_pickle('X.pkl');D1=pd.Timestamp('2025-01-01',tz='UTC');D2=pd.Timestamp('2026-08-01',tz='UTC')
cut=X.type.str.contains('annonce|retrait_(?:upbit|bithumb)').map({True:D2,False:D1});dev=X.t<cut
for ty,g in X[dev].groupby('type'):
    for dl in(1,2,5,15):
        s=f'{ty:18s}+{dl:2d} '
        for h in(5,15,60,240,1440):
            r=g[g.delai==dl].groupby('t')[f'r{h}'].mean().dropna()
            s+=f'| {h}: n{len(r)} hausse{(r>0).mean()*100:3.0f}% moy{r.mean()*100:+6.2f} med{r.median()*100:+6.2f} '
        print(s)
