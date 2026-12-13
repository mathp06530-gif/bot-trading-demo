"""Piste 3b précise : robot qui achète 2 minutes après l'annonce « Binance Will List » sur OKX/Gate/KuCoin
(bougies 1 min), revend après 15 min, 1 h ou 4 h. Frais + glissement : 1 % aller-retour (petites cryptos)."""
import json,urllib.request,time,statistics as st,concurrent.futures as cf
L={x["tok"]:x for x in json.load(open("/home/user/labo/listings.json"))}
A=json.load(open("/home/user/labo/annonce_pump.json"))
def get(u):
    for i in range(3):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=20))
        except Exception: time.sleep(1)
def m1(a):
    tok=a["tok"]; s=L[tok]["t"]//1000; t0=s-300; t1=s+4*3600+120
    if a["src"]=="okx":
        out={};after=(t1+60)*1000
        for _ in range(4):
            d=get(f"https://www.okx.com/api/v5/market/history-candles?instId={tok}-USDT&bar=1m&after={after}&limit=100")
            if not d or not d.get("data"): break
            for k in d["data"]: out[int(k[0])//1000]=(float(k[1]),float(k[4]))
            after=d["data"][-1][0]
            if int(after)//1000<t0: break
        c=out
    elif a["src"]=="gate":
        d=get(f"https://api.gateio.ws/api/v4/spot/candlesticks?currency_pair={tok}_USDT&interval=1m&from={t0}&to={t1}")
        c={int(k[0]):(float(k[5]),float(k[2])) for k in d} if isinstance(d,list) else {}
    else:
        d=get(f"https://api.kucoin.com/api/v1/market/candles?type=1min&symbol={tok}-USDT&startAt={t0}&endAt={t1}")
        c={int(k[0]):(float(k[1]),float(k[2])) for k in d["data"]} if d and d.get("data") else {}
    ts=sorted(c)
    if len(ts)<200: return None
    def px_at(t):
        cand=[x for x in ts if x>=t]; return c[cand[0]][0] if cand else None
    pre=px_at(s-120)
    if not pre: return None
    r=dict(tok=tok,date=a["date"])
    for dl in (2,5,10,20):
        e=px_at(s+dl*60)
        if not e: return None
        r[f"monte_avant_{dl}"]=round((e/pre-1)*100,1)
        for m in (15,60,240):
            x=px_at(s+dl*60+m*60); r[f"d{dl}_r{m}m"]=round((x/e-1)*100-1,2) if x else None
    return r
with cf.ThreadPoolExecutor(6) as ex: R=[r for r in ex.map(m1,A) if r]
json.dump(R,open("/home/user/labo/annonce_1min.json","w"),indent=0)
print(len(R))
for dl in (2,5,10,20):
  for m in (15,60,240):
    k=f"d{dl}_r{m}m"; v=[x[k] for x in R if x.get(k) is not None]
    a=[x[k] for x in R if x.get(k) is not None and x["date"]<"2023"]; b=[x[k] for x in R if x.get(k) is not None and x["date"]>="2023"]
    print(f"entrée +{dl} min, sortie +{m} min : n {len(v)} moy {st.mean(v):.1f} méd {st.median(v):.1f} gagnants {sum(y>0 for y in v)/len(v)*100:.0f}% | 2020-22 moy {st.mean(a):.1f} méd {st.median(a):.1f} | 2023-26 n {len(b)} moy {st.mean(b):.1f} méd {st.median(b):.1f}")
