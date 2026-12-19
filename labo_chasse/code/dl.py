import os,sys,urllib.request,concurrent.futures as cf,datetime as dt
SYMS=__import__("sys").argv[1].split(",")
ROOT="/home/user/labo/data"
def get(key):
    p=os.path.join(ROOT,key)
    if os.path.exists(p): return 0
    os.makedirs(os.path.dirname(p),exist_ok=True)
    for i in range(4):
        try:
            b=urllib.request.urlopen("https://data.binance.vision/"+key,timeout=60).read()
            open(p,"wb").write(b); return len(b)
        except urllib.error.HTTPError as e:
            if e.code==404: return 0
            err=e
        except Exception as e: err=e
        __import__('time').sleep(1+2*i)
    print("FAIL",key,err,file=sys.stderr); return 0
keys=[]
for s in SYMS:
    y,m=2021,6
    while (y,m)<=(2026,11):
        keys.append(f"data/futures/um/monthly/klines/{s}/1m/{s}-1m-{y}-{m:02d}.zip")
        m+=1
        if m>12: y,m=y+1,1
    d=dt.date(2021,6,1)
    while d<=dt.date(2026,12,17):
        keys.append(f"data/futures/um/daily/metrics/{s}/{s}-metrics-{d}.zip")
        if d>=dt.date(2026,12,1): keys.append(f"data/futures/um/daily/klines/{s}/1m/{s}-1m-{d}.zip")
        d+=dt.timedelta(1)
with cf.ThreadPoolExecutor(32) as ex: n=sum(ex.map(get,keys))
print(len(keys),"keys",n,"bytes")
