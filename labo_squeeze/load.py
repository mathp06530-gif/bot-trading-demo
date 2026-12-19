import sys, os, glob, zipfile, io, numpy as np, pandas as pd
R="/home/user/data/raw/futures/um"; OUT="/home/user/data/pq"
os.makedirs(OUT,exist_ok=True)
def rd(f, header):
    with zipfile.ZipFile(f) as z:
        b=z.read(z.namelist()[0])
    first=b[:20].decode(errors="ignore")
    h=0 if first[0].isalpha() else None
    return pd.read_csv(io.BytesIO(b),header=h)
for s in sys.argv[1:]:
    p=s+"USDT"
    ks=[rd(f,1) for f in sorted(glob.glob(f"{R}/monthly/klines/{p}/5m/*.zip"))]
    if not ks: print("no",p); continue
    k=pd.concat([x.iloc[:,:11].set_axis(["t","o","h","l","c","v","ct","qv","n","tbv","tbq"],axis=1) for x in ks])
    k=k[["t","o","h","l","c","qv","tbq"]].astype(float); k["t"]=k.t.astype("int64")
    k=k.drop_duplicates("t").sort_values("t")
    fs=[rd(f,1) for f in sorted(glob.glob(f"{R}/monthly/fundingRate/{p}/*.zip"))]
    fu=pd.concat([x.iloc[:,[0,2]].set_axis(["t","fr"],axis=1) for x in fs]).astype(float).drop_duplicates("t").sort_values("t")
    ms=[]
    for f in sorted(glob.glob(f"{R}/daily/metrics/{p}/*.zip")):
        try: x=rd(f,1); ms.append(x.iloc[:,[0,2]].set_axis(["t","oi"],axis=1))
        except Exception as e: pass
    m=pd.concat(ms); m["t"]=pd.to_datetime(m.t).astype("int64")//10**6
    m=m.drop_duplicates("t").sort_values("t")
    k.to_pickle(f"{OUT}/{p}_k.pkl"); fu.to_pickle(f"{OUT}/{p}_f.pkl"); m.to_pickle(f"{OUT}/{p}_m.pkl")
    print(p,len(k),len(fu),len(m))
