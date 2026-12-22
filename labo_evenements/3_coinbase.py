from commun import DEPOT, UNION
import json,urllib.request,urllib.error,time,datetime as dt
from concurrent.futures import ThreadPoolExecutor
A='https://api.exchange.coinbase.com/products'
def g(u):
    for i in range(7):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=30))
        except urllib.error.HTTPError as e:
            if e.code in(400,404): return []
            time.sleep(1+i)
        except Exception: time.sleep(1+i)
    return []
iso=lambda t:t.strftime('%Y-%m-%dT%H:%M:%SZ')
def first(p):
    t=dt.datetime(2020,1,1);prem=None
    while t<dt.datetime(2026,12,20):
        d=g(f'{A}/{p}/candles?granularity=86400&start={iso(t)}&end={iso(t+dt.timedelta(days=299))}');time.sleep(.15)
        if d: prem=dt.datetime.utcfromtimestamp(d[-1][0]);break
        t+=dt.timedelta(days=299)
    if prem is None or prem<=dt.datetime(2020,1,2): return p,None
    for k in range(6):
        a=prem+dt.timedelta(hours=4*k)
        d=g(f'{A}/{p}/candles?granularity=60&start={iso(a)}&end={iso(a+dt.timedelta(minutes=239))}');time.sleep(.15)
        if d: return p,dt.datetime.utcfromtimestamp(d[-1][0]).isoformat()
    return p,None
P=[x['id'] for x in g(A) if x['quote_currency']=='USD']
with ThreadPoolExecutor(5) as ex: R={p[:-4]:t for p,t in ex.map(first,P) if t}
json.dump(R,open('coinbase.json','w'));print(len(P),len(R),sorted(R.items(),key=lambda x:x[1])[-5:])
