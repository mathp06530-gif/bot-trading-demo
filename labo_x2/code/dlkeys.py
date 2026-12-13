import sys,os,urllib.request,concurrent.futures as cf,time
ROOT="/home/user/labo/data"
def get(key):
    p=os.path.join(ROOT,key)
    if os.path.exists(p): return 0
    os.makedirs(os.path.dirname(p),exist_ok=True)
    for i in range(5):
        try:
            b=urllib.request.urlopen("https://data.binance.vision/"+key,timeout=60).read()
            open(p,"wb").write(b); return 1
        except Exception as e:
            if "404" in str(e): return 0
            time.sleep(1+2*i)
    print("FAIL",key,file=sys.stderr); return 0
keys=[l.strip() for l in open(sys.argv[1]) if l.strip()]
with cf.ThreadPoolExecutor(int(sys.argv[2]) if len(sys.argv)>2 else 24) as ex: n=sum(ex.map(get,keys))
print("ok",n,"/",len(keys))
