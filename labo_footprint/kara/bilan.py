import pandas as pd, numpy as np
from signaux import TESTS
CELL=0.00625  # % par case
def tab(mode):
    d=pd.read_pickle(f'trades_{mode}.pkl'); d['periode']=np.where(d.mois<'2023','2020-22','2023-26')
    d['brut_pct']=d.pnl*CELL; d['R_brut']=d.pnl/d.risque
    d['R_taker']=(d.pnl-0.10/CELL)/d.risque; d['R_maker']=(d.pnl-0.04/CELL)/d.risque
    g=d.groupby(['test','p1','p2','periode']).agg(n=('pnl','size'),reussite=('pnl',lambda x:(x>0).mean()),
        brut_pct=('brut_pct','mean'),risque_pct=('risque',lambda x:x.mean()*CELL),R_brut=('R_brut','mean'),
        net_pct_maker=('brut_pct',lambda x:x.mean()-0.04),net_pct_taker=('brut_pct',lambda x:x.mean()-0.10)).unstack('periode')
    return d,g
dv,gv=tab('vrai'); dm,gm=tab('melange')
pd.set_option('display.width',250)
for t,(nom,_) in TESTS.items():
    print(f'\n### {t}. {nom}')
    x=gv.loc[t]; y=gm.loc[t]
    show=pd.DataFrame({'n 20-22':x[('n','2020-22')],'réussite 20-22':x[('reussite','2020-22')],'brut% 20-22':x[('brut_pct','2020-22')],
      'n 23-26':x[('n','2023-26')],'réussite 23-26':x[('reussite','2023-26')],'brut% 23-26':x[('brut_pct','2023-26')],
      'risque% 23-26':x[('risque_pct','2023-26')],'R brut 23-26':x[('R_brut','2023-26')],
      'net% maker 23-26':x[('net_pct_maker','2023-26')],'net% taker 23-26':x[('net_pct_taker','2023-26')],
      'réussite MÉLANGÉ 23-26':y[('reussite','2023-26')],'brut% MÉLANGÉ 23-26':y[('brut_pct','2023-26')]})
    print(show.round(4).to_string())
