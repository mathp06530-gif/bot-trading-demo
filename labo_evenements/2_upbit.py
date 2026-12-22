from commun import DEPOT, UNION
# 1res bougies Upbit KRW et Coinbase USD
import json,urllib.request,time,datetime as dt
def g(u):
    for i in range(7):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=30))
        except Exception as e: err=e; time.sleep(.6+i)
    print('ECHEC',u,err); return []
up={}
for m in [x['market'] for x in g('https://api.upbit.com/v1/market/all') if x['market'].startswith('KRW-')]:
    to='';prem=None
    while True:
        d=g(f'https://api.upbit.com/v1/candles/weeks?market={m}&count=200'+to); time.sleep(.12)
        if not d: break
        prem=d[-1]['candle_date_time_utc']
        if len(d)<200: break
        to='&to='+prem+'Z'
    if not prem: continue
    fin=(dt.datetime.fromisoformat(prem)+dt.timedelta(days=8)).isoformat()+'Z'
    h=g(f'https://api.upbit.com/v1/candles/minutes/60?market={m}&count=200&to={fin}');time.sleep(.12)
    if not h: continue
    h0=h[-1]['candle_date_time_utc']
    f2=(dt.datetime.fromisoformat(h0)+dt.timedelta(hours=1)).isoformat()+'Z'
    mi=g(f'https://api.upbit.com/v1/candles/minutes/1?market={m}&count=60&to={f2}');time.sleep(.12)
    up[m[4:]]=mi[-1]['candle_date_time_utc'] if mi else h0
json.dump(up,open('upbit.json','w')); print('upbit',len(up),sorted(up.items(),key=lambda x:x[1])[-8:])
