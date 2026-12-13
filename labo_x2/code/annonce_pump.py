"""Piste 3b : acheter un token sur une AUTRE plateforme (OKX, Gate, KuCoin) juste après
l'annonce « Binance Will List », revendre 1 h / 4 h / 24 h / 72 h après. Entrée = ouverture
de la 1re bougie 1 h qui commence APRÈS l'annonce (donc 0-60 min de retard)."""
import json,urllib.request,time,datetime,statistics as st
L=json.load(open("/home/user/labo/listings.json"))
def get(u):
    for i in range(4):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=30))
        except Exception: time.sleep(1.5)
def candles(tok,t0):
    s=t0//1000; a=s-6*3600; b=s+80*3600
    d=get(f"https://www.okx.com/api/v5/market/history-candles?instId={tok}-USDT&bar=1H&after={(b+3600)*1000}&limit=100")
    if d and d.get("data"):
        c=[(int(x[0])//1000,float(x[1]),float(x[2]),float(x[3]),float(x[4])) for x in d["data"]]
        c=[x for x in c if a<=x[0]<=b]
        if len(c)>20: return "okx",sorted(c)
    d=get(f"https://api.gateio.ws/api/v4/spot/candlesticks?currency_pair={tok}_USDT&interval=1h&from={a}&to={b}")
    if isinstance(d,list) and len(d)>20:
        return "gate",sorted((int(x[0]),float(x[5]),float(x[3]),float(x[4]),float(x[2])) for x in d)
    d=get(f"https://api.kucoin.com/api/v1/market/candles?type=1hour&symbol={tok}-USDT&startAt={a}&endAt={b}")
    if d and d.get("data") and len(d["data"])>20:
        return "kucoin",sorted((int(x[0]),float(x[1]),float(x[3]),float(x[4]),float(x[2])) for x in d["data"])
    return None,None
out=[]
import concurrent.futures as cf
with cf.ThreadPoolExecutor(8) as ex: CC=list(ex.map(lambda x:candles(x['tok'],x['t']),L))
for x,(src,c) in zip(L,CC):
    if not c: continue
    s=x["t"]//1000
    after=[k for k in c if k[0]>=s]
    before=[k for k in c if k[0]<s]
    if len(after)<73 or not before: continue
    e=after[0][1]; pre=before[-1][4]
    r=dict(tok=x["tok"],date=datetime.datetime.fromtimestamp(s,datetime.UTC).strftime("%Y-%m-%d %H:%M"),src=src,
           saut_avant_entree=round((e/pre-1)*100,1))
    for h in (1,4,24,72): r[f"r{h}h"]=round((after[h][1]/e-1)*100,2)
    r["max24"]=round((max(k[2] for k in after[:24])/e-1)*100,1)
    out.append(r); print(r)
json.dump(out,open("/home/user/labo/annonce_pump.json","w"),indent=0)
