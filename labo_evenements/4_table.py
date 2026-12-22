from commun import DEPOT, UNION
import json,re,pandas as pd
R=json.load(open('ann.json'));E=[]
STOP={'AND','THE','USDT','BUSD','BTC','ETH','BNB','USD','M','ON','WITH','SEED','TAG','VIP','FDUSD','USDC','USDS','TUSD','TFUEL?'}
def add(k,t,toks):
    for x in toks:
        x=x.strip()
        if re.fullmatch(r'[A-Z0-9]{1,15}',x) and x not in STOP and not x.isdigit(): E.append((k,pd.Timestamp(t,unit='ms'),x))
for c,t,ti,_ in R:
    ti=ti.replace('\xa0',' ')
    if m:=re.search(r'^Binance Will Delist (.*?)(?: on |\s*\(|\s*-|$)',ti): add('retrait_spot',t,re.split(r',|&| and ',m[1]))
    elif 'Monitoring Tag' in ti and (m:=re.search(r'(?:Include|Tag to|Tags? (?:for|on)) (.*?)(?:,? and Remove|,? Remove| on 20|\(|$)',ti)): add('surveillance',t,re.split(r',|&| and ',m[1].replace('Include','')))
    elif 'Futures Will Delist' in ti: add('retrait_contrat',t,[x for x in re.findall(r'\b([A-Z0-9]+)USDT\b',ti)])
    elif re.search(r'Margin Will Delist',ti) and (m:=re.search(r'Delist (.*?)(?: on | as | from | From |\(|-|$)',ti)): add('retrait_marge',t,[x for x in re.split(r',|&| and ',m[1]) if '/' not in x])
    elif re.search(r'^Binance (Announce.*)?.*Will List ',ti) and 'Futures' not in ti: add('ajout_spot',t,re.findall(r'\(([A-Za-z0-9]+)\)',ti))
    elif 'on Binance HODLer' in ti and ti.startswith('Introducing'): add('ajout_spot',t,re.findall(r'\(([A-Z0-9]+)\)',ti)[:1])
for n,k in(('upbit','ouverture_upbit'),('coinbase','ouverture_coinbase')):
    for x,t in json.load(open(n+'.json')).items(): E.append((k,pd.Timestamp(t),x))
E=pd.DataFrame(E,columns=['type','t','tok']).drop_duplicates()
import os
have={f[:-4] for f in os.listdir(UNION+'/4h')}
rows=[]
for r in E.itertuples():
    for p in('','1000','1000000','1M'):
        s=p+r.tok+'USDT'
        if s in have:
            d=pd.read_pickle(f'{UNION}/4h/{s}.pkl')
            t=r.t.tz_localize('UTC')
            if d is not None and len(d) and d.index[0]<=t-pd.Timedelta('4h') and d.index[-1]>=t: rows.append((r.type,t,r.tok,s,(t-d.index[0]).days)); break
T=pd.DataFrame(rows,columns=['type','t','tok','sym','age']).sort_values('t').reset_index(drop=True)
T.to_pickle('table.pkl')
print(E.groupby(['type',E.t.dt.year]).size().unstack(fill_value=0));print(T.groupby(['type',T.t.dt.year]).size().unstack(fill_value=0))
