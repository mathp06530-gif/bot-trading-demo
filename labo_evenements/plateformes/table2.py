from commun import ANCIEN, ICI, UNION
import json,os,sys,pandas as pd
from labo_union import donnees as D, specialistes as S
J=lambda n:json.load(open(n+'.json'));E=[]
for x,v in J('bithumb').items(): E.append(('ouverture_bithumb',v[0],x))
for x,v in J('okx_spot').items(): E.append(('ouverture_okx',v,x))
for x,v in J('kraken').items(): E.append(('ouverture_kraken',v,x))
for e in J('rh')['events']:
    if e['cex'] in('upbit','bithumb') and e['type'] in('spot_listing','spot_delisting'):
        E.append((('annonce_' if e['type']=='spot_listing' else 'retrait_')+e['cex'],pd.Timestamp(e['detected_at_us'],unit='us').isoformat(),e['ticker']))
I=[('2025-12-01 18:00','HBAR MNT VET FLR SEI IMX','SKL AKT LPT SNX HNT CVX'),('2025-01-08 21:15','LPT CRV ADA SUI','SNX AVAX'),('2025-04-04 20:15','','NEAR LPT'),('2025-10-08 20:15','AERO IP','MKR'),('2026-08-05 20:15','BNB','UNI NEAR')]
for t,a,b in I: E+=[('indice_ajout',t,x) for x in a.split()]+[('indice_retrait',t,x) for x in b.split()]
sy=set(D.symboles());R=[]
debut={}
for f in os.listdir(UNION+'/4h'):
    d=pd.read_pickle(UNION+'/4h/'+f)
    if d is None or not len(d): continue
    s=f[:-4]; we=d.index.dayofweek>=5
    if s in S.HORS or (we.any() and d.volume[we].mean()<.4*d.volume[~we].mean()): debut[s]=None; continue
    debut[s]=d.index[0]
    if d.index[0]>pd.Timestamp('2020-02-01',tz='UTC'): R.append(('ouverture_contrat',d.index[0],s,s,0))
for k,t,x in E:
    t=pd.Timestamp(t.replace('?',''),tz='UTC')
    if t<pd.Timestamp('2020-03-01',tz='UTC') or t>pd.Timestamp('2026-12-20',tz='UTC'): continue
    for p in('','1000','1000000','1M'):
        s=p+x+'USDT'
        if s in sy:
            d0=debut.get(s,pd.Timestamp('2026-11-30',tz='UTC'))
            if d0 is not None and d0<=t-pd.Timedelta('4h'): R.append((k,t,x,s,(t-d0).days))
            break
T=pd.DataFrame(R,columns=['type','t','tok','sym','age']).sort_values('t').reset_index(drop=True);T.to_pickle('table.pkl')
print(T.groupby(['type',T.t.dt.year]).size().unstack(fill_value=0))
