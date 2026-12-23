from commun import ANCIEN, ICI, UNION
import json,urllib.request,urllib.error,time,datetime as dt,sys
from concurrent.futures import ThreadPoolExecutor
def g(u,n=6):
    for i in range(n):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=30))
        except urllib.error.HTTPError as e:
            if e.code in(400,404): return None
            time.sleep(1+2*i)
        except Exception: time.sleep(1+2*i)
    return None
iso=lambda ms:dt.datetime.fromtimestamp(ms/1000,dt.UTC).isoformat()[:19]
def bithumb():
    R={}
    def un(m):
        to='';prem=None
        while True:
            d=g(f'https://api.bithumb.com/v1/candles/days?market={m}&count=200'+to);time.sleep(.1)
            if not d: break
            prem=d[-1]['candle_date_time_utc']
            if len(d)<200: break
            to='&to='+prem.replace('T','%20')
        if not prem: return
        fin=(dt.datetime.fromisoformat(prem)+dt.timedelta(hours=24+9))   # to est en heure de Seoul
        d=g(f'https://api.bithumb.com/v1/candles/minutes/60?market={m}&count=48&to={fin.isoformat().replace("T","%20")}');time.sleep(.1)
        if not d: R[m[4:]]=prem+'?';return
        h=dt.datetime.fromisoformat(d[-1]['candle_date_time_utc'])
        d=g(f'https://api.bithumb.com/v1/candles/minutes/1?market={m}&count=70&to={(h+dt.timedelta(hours=10)).isoformat().replace("T","%20")}');time.sleep(.1)
        R[m[4:]]=d[-1]['candle_date_time_utc'] if d else h.isoformat()+'?'
    M=[x['market'] for x in g('https://api.bithumb.com/v1/market/all') if x['market'].startswith('KRW-')]
    with ThreadPoolExecutor(4) as ex: list(ex.map(un,M))
    return R
def okx_spot():
    R={}
    for x in g('https://www.okx.com/api/v5/public/instruments?instType=SPOT')['data']:
        if x['listTime'] and x['quoteCcy'] in('USDT','USD'): R[x['baseCcy']]=min(R.get(x['baseCcy'],'9'),iso(int(x['listTime'])))
    return R
def okx_ann():
    R=[]
    for ty in('announcements-new-listings','announcements-delistings'):
        p=1
        while True:
            d=g(f'https://www.okx.com/api/v5/support/announcements?annType={ty}&page={p}');time.sleep(.5)
            if not d or not d.get('data') or not d['data'][0]['details']: break
            R+=[(ty,iso(int(a['pTime'])),a['title']) for a in d['data'][0]['details']]
            if p>=int(d['data'][0].get('totalPage',1)): break
            p+=1
    return R
def kraken():
    R={}
    def un(kv):
        k,v=kv
        d=g(f'https://api.kraken.com/0/public/Trades?pair={k}&since=0&count=1');time.sleep(1.2)
        try: R[v['wsname'].split('/')[0]]=iso(next(z for n,z in d['result'].items() if n!='last')[0][2]*1000)
        except Exception: pass
    P=g('https://api.kraken.com/0/public/AssetPairs')['result']
    with ThreadPoolExecutor(3) as ex: list(ex.map(un,[(k,v) for k,v in P.items() if v['quote']=='ZUSD']))
    return R
def robin():
    d=g('https://nummus.robinhood.com/currency_pairs/');r=d['results'];return [r[0].get(k) for k in()]+[{k:(v if not isinstance(v,dict) else '..') for k,v in x.items()} for x in r]
if __name__=="__main__":
  for n in sys.argv[1:]:
      r=globals()[n]();json.dump(r,open(n+'.json','w'));print(n,len(r),(sorted(r.items(),key=lambda z:z[1])[-4:] if isinstance(r,dict) else r[-1:]),flush=True)
