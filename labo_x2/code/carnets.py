"""Piste 2 (vraie exécution) : meilleurs prix acheteur/vendeur des carnets, relevés en même temps sur
5 plateformes USDT. Arbitrage exécutable si (meilleur bid ailleurs) / (meilleur ask ici) - 1 > frais 0,2 %."""
import json,urllib.request,time,concurrent.futures as cf
def g(u):
    try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=10))
    except Exception: return None
def bb(ex,c):
    if ex=="binance":
        d=g(f"https://data-api.binance.vision/api/v3/ticker/bookTicker?symbol={c}USDT"); return (float(d["bidPrice"]),float(d["askPrice"])) if d else None
    if ex=="okx":
        d=g(f"https://www.okx.com/api/v5/market/ticker?instId={c}-USDT"); d=d and d.get("data"); return (float(d[0]["bidPx"]),float(d[0]["askPx"])) if d else None
    if ex=="kucoin":
        d=g(f"https://api.kucoin.com/api/v1/market/orderbook/level1?symbol={c}-USDT"); d=d and d.get("data"); return (float(d["bestBid"]),float(d["bestAsk"])) if d else None
    if ex=="gate":
        d=g(f"https://api.gateio.ws/api/v4/spot/tickers?currency_pair={c}_USDT"); return (float(d[0]["highest_bid"]),float(d[0]["lowest_ask"])) if d else None
    if ex=="mexc":
        d=g(f"https://api.mexc.com/api/v3/ticker/bookTicker?symbol={c}USDT"); return (float(d["bidPrice"]),float(d["askPrice"])) if d else None
EXS=["binance","okx","kucoin","gate","mexc"]; COINS=["BTC","ETH","SOL","DOGE","PEPE","WIF","FLOKI","BONK","SUI","LINK"]
stats={c:{"n":0,"gt0":0,"gt02":0,"best":-9} for c in COINS}
for it in range(40):
    with cf.ThreadPoolExecutor(50) as ex:
        fut={(e,c):ex.submit(bb,e,c) for e in EXS for c in COINS}
    for c in COINS:
        q={e:fut[(e,c)].result() for e in EXS if fut[(e,c)].result()}
        if len(q)<2: continue
        best=max(q[b][0]/q[a][1]-1 for a in q for b in q if a!=b)*100
        s=stats[c]; s["n"]+=1; s["gt0"]+=best>0; s["gt02"]+=best>0.2; s["best"]=max(s["best"],round(best,3))
    time.sleep(3)
for c,s in stats.items(): print(c,s)
json.dump(stats,open("/home/user/labo/carnets_res.json","w"),indent=1)
