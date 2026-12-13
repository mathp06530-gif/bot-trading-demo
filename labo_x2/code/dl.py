import sys,os,urllib.request,concurrent.futures as cf
sys.path.insert(0,"/home/user/scripts")
from s3list import ls
ROOT="/home/user/labo/data"
def get(key):
    p=os.path.join(ROOT,key)
    if os.path.exists(p): return 0
    os.makedirs(os.path.dirname(p),exist_ok=True)
    for i in range(4):
        try:
            b=urllib.request.urlopen("https://data.binance.vision/"+key,timeout=60).read()
            open(p,"wb").write(b); return len(b)
        except Exception as e:
            err=e; __import__('time').sleep(1+i*2)
    print("FAIL",key,err,file=sys.stderr); return 0
def keys_for(prefix):
    return [k for k in ls(prefix) if k.endswith(".zip")]
if __name__=="__main__":
    prefixes=[l.strip() for l in open(sys.argv[1]) if l.strip()]
    with cf.ThreadPoolExecutor(8) as ex:
        allk=[k for ks in ex.map(keys_for,prefixes) for k in ks]
    print(len(allk),"files")
    with cf.ThreadPoolExecutor(24) as ex:
        n=sum(ex.map(get,allk))
    print("bytes",n)
