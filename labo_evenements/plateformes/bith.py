from commun import ANCIEN, ICI, UNION
import json,time,datetime as dt
from src import g
R={};M=[x['market'] for x in g('https://api.bithumb.com/v1/market/all') if x['market'].startswith('KRW-')]
S=lambda t:t.isoformat().replace('T','%20')
def ut(x): return dt.datetime.fromisoformat(x)
from concurrent.futures import ThreadPoolExecutor
def un(m):
    d=g(f'https://api.bithumb.com/v1/candles/months?market={m}&count=200');time.sleep(.1)
    if not d: return
    fin=ut(d[-1]['candle_date_time_utc'])+dt.timedelta(days=33,hours=9)
    for u,del_ in(('days',dt.timedelta(days=2)),('minutes/60',dt.timedelta(hours=2)),('minutes/1',None)):
        n=200 if u!='minutes/1' else 180
        d=g(f'https://api.bithumb.com/v1/candles/{u}?market={m}&count={n}&to={S(fin)}');time.sleep(.1)
        if not d: return
        p=ut(d[-1]['candle_date_time_utc']); 
        if del_: fin=p+del_+dt.timedelta(hours=9)
    R[m[4:]]=(p.isoformat(),len(d))
with ThreadPoolExecutor(6) as ex: list(ex.map(un,M))
json.dump(R,open('bithumb.json','w'));print(len(M),len(R),sorted(R.items(),key=lambda x:x[1])[-6:])
import collections;print(sorted(collections.Counter(v[0][:4] for v in R.values()).items()))
