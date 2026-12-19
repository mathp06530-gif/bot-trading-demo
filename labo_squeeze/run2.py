import sys; sys.path.insert(0,".")
from bt import *
import pickle, json
Ds=pickle.load(open("/home/user/data/Ds.pkl","rb"))
def go(name,**kw):
    P=dict(BASE); P.update(kw); T=[]
    for D in Ds.values(): T+=run(D,P)
    df=pd.DataFrame(T)
    if len(df)==0: print(f"{name:45s} 0 trade"); return df
    dev=df[df.year<=2023]; ex=df[df.year>=2024]
    f=lambda x: f"{len(x):4d} tr {x.R.mean() if len(x) else 0:+.2f}R gag {(x.net>0).mean()*100 if len(x) else 0:3.0f}%"
    print(f"{name:45s} TOUT {f(df)} | 22-23 {f(dev)} | 24-26 {f(ex)} | TP1 {df.tp1.mean()*100:.0f}% stop {df.sd.median()*100:.2f}%")
    return df
if __name__=="__main__":
    go("EXACT")
    go("EXACT conditions dans les 2 dernieres h",persist=24)
    go("seuils assouplis (r4>=3%, OI>=5%, fund>=.02%, range<1%)",persist=24,r4lo=.03,r4hi=.2,oilo=.05,oihi=1,fund=.0002,rng30=.01)
    go("idem fund>=.01% (neutre+)",persist=24,r4lo=.03,r4hi=.2,oilo=.05,oihi=1,fund=.0001,rng30=.01)
    go("sans OI, sans range, exact sinon",persist=24,use_oi=False,use_rng=False)
    go("sans OI",persist=24,use_oi=False)
    go("sans funding",persist=24,use_fund=False)
    go("sans OI ni funding",persist=24,use_oi=False,use_fund=False)
    go("sans OI ni funding ni range",persist=24,use_oi=False,use_fund=False,use_rng=False)
    go("hausse 4h seule + declencheur",persist=24,use_oi=False,use_fund=False,use_rng=False,r4hi=1)
