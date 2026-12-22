from commun import DEPOT, UNION
import pandas as pd,numpy as np
# jour du mois et 1er mois : calendriers mensuels publics
S={'ARB':(16,'2024-04'),'APT':(12,'2023-11'),'STRK':(15,'2024-05'),'SUI':(1,'2023-07'),'DYDX':(1,'2024-01'),'ZRO':(20,'2025-07'),'APE':(17,'2023-04'),'EIGEN':(1,'2025-11'),'SEI':(15,'2024-09')}
B=pd.read_pickle(UNION+'/4h/BTCUSDT.pkl').open; L=[]
for s,(j,d) in S.items():
    o=pd.read_pickle(f'{UNION}/4h/{s}USDT.pkl').open
    for m in pd.date_range(d+'-01','2026-11-01',freq='MS',tz='UTC'):
        for dec in range(0,28):
            t=m+pd.Timedelta(days=j-1+dec)
            for n,a,b in(('-7j a 0',-7,0),('-3j a 0',-3,0),('0 a +1j',0,1),('0 a +7j',0,7)):
                x=[k.get(t+pd.Timedelta(days=z)) for k in(o,B) for z in(a,b)]
                if None in x: continue
                L.append((s,m,dec,n,x[1]/x[0]-1,x[1]/x[0]-x[3]/x[2]))
D=pd.DataFrame(L,columns=['s','m','dec','n','r','rb'])
for n,g in D.groupby('n'):
    for nom,q in(('<=2024',g.m<'2025-01-01'),('2025-26',g.m>='2025-01-01')):
        e=g[q&(g.dec==0)];c=g[q&(g.dec.between(9,18))]
        print(n,nom,len(e),f'baisse {(e.r<0).mean()*100:.0f}% (temoin {(c.r<0).mean()*100:.0f}%) vente brut {-e.r.mean()*100:+.2f} (temoin {-c.r.mean()*100:+.2f}) contre BTC {-e.rb.mean()*100:+.2f} (temoin {-c.rb.mean()*100:+.2f})')
