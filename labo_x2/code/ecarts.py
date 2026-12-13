"""Piste 2 : écarts de prix entre plateformes (Binance, OKX, KuCoin, Gate, MEXC, Coinbase, Kraken).
Bougies 1 min des ~16 dernières heures, clôture à la même minute. Un arbitrage n'est gagnant que si
l'écart dépasse les frais : 0,1 % taker x 2 plateformes + ~0,05 % de glissement = 0,25 % minimum
(sans compter le transfert entre plateformes, qui prend 1 à 30 min et coûte des frais de retrait)."""
import json,urllib.request,time,pandas as pd,numpy as np
def g(u):
    for i in range(3):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=20))
        except Exception: time.sleep(1)
def binance(c): d=g(f"https://data-api.binance.vision/api/v3/klines?symbol={c}USDT&interval=1m&limit=1000"); return {int(k[0])//1000:float(k[4]) for k in d} if d else {}
def okx(c):
    out={};after=""
    for _ in range(4):
        d=g(f"https://www.okx.com/api/v5/market/history-candles?instId={c}-USDT&bar=1m&limit=100{after}")
        if not d or not d.get("data"): break
        for k in d["data"]: out[int(k[0])//1000]=float(k[4])
        after=f"&after={d['data'][-1][0]}"
    # complète avec plus de pages
    for _ in range(6):
        d=g(f"https://www.okx.com/api/v5/market/history-candles?instId={c}-USDT&bar=1m&limit=100{after}")
        if not d or not d.get("data"): break
        for k in d["data"]: out[int(k[0])//1000]=float(k[4])
        after=f"&after={d['data'][-1][0]}"
    return out
def kucoin(c): d=g(f"https://api.kucoin.com/api/v1/market/candles?type=1min&symbol={c}-USDT"); return {int(k[0]):float(k[2]) for k in d["data"]} if d and d.get("data") else {}
def gate(c): d=g(f"https://api.gateio.ws/api/v4/spot/candlesticks?currency_pair={c}_USDT&interval=1m&limit=1000"); return {int(k[0]):float(k[2]) for k in d} if isinstance(d,list) else {}
def mexc(c): d=g(f"https://api.mexc.com/api/v3/klines?symbol={c}USDT&interval=1m&limit=1000"); return {int(k[0])//1000:float(k[4]) for k in d} if isinstance(d,list) else {}
def coinbase(c): d=g(f"https://api.exchange.coinbase.com/products/{c}-USD/candles?granularity=60"); return {int(k[0]):float(k[4]) for k in d} if isinstance(d,list) else {}
def kraken(c):
    d=g(f"https://api.kraken.com/0/public/OHLC?pair={c}USD&interval=1")
    if not d or d.get("error"): return {}
    k=[v for kk,v in d["result"].items() if kk!="last"][0]; return {int(x[0]):float(x[4]) for x in k}
EX=dict(binance=binance,okx=okx,kucoin=kucoin,gate=gate,mexc=mexc,coinbase=coinbase,kraken=kraken)
res={}
for c in ["BTC","ETH","SOL","XRP","DOGE","PEPE","WIF","LINK","SUI","FLOKI","BONK","TRX"]:
    df=pd.DataFrame({e:pd.Series(f(c)) for e,f in EX.items()}).dropna(axis=1,how="all")
    df=df.dropna(thresh=3)
    if df.shape[1]<2: continue
    mx=df.max(axis=1); mn=df.min(axis=1); gap=(mx/mn-1)*100
    # coinbase/kraken cotent en USD (pas USDT) : écart USDT/USD inclus -> on le note
    res[c]=dict(plateformes=list(df.columns),minutes=len(df),ecart_median=round(gap.median(),3),ecart_p99=round(gap.quantile(.99),3),
                minutes_au_dessus_0_25=round((gap>0.25).mean()*100,2),minutes_au_dessus_0_5=round((gap>0.5).mean()*100,2))
    print(c,res[c],flush=True)
    # sans les plateformes en USD
    d2=df.drop(columns=[x for x in ["coinbase","kraken"] if x in df.columns]).dropna(thresh=2)
    gap2=(d2.max(axis=1)/d2.min(axis=1)-1)*100
    res[c]["usdt_seul_ecart_median"]=round(gap2.median(),3); res[c]["usdt_seul_minutes_>0_25"]=round((gap2>0.25).mean()*100,2)
json.dump(res,open("/home/user/labo/ecarts_res.json","w"),indent=1)
