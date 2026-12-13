"""Piste 3a : vendre (perpétuel) un nouveau token listé sur Binance, à la clôture du 1er jour
où le perpétuel existe ET le spot est listé depuis >= 1 jour ; tenir 7 ou 30 jours. Gains = baisse du prix
+ financement reçu/payé ; frais 0,2 % aller-retour. Stop de secours : +100 % (perte max = mise)."""
import json,glob,zipfile,io,datetime,pandas as pd,numpy as np
L=json.load(open("/home/user/labo/listings.json"))
fund=pd.read_pickle("/home/user/labo/funding.pkl"); fund["day"]=fund.t.dt.floor("D")
FD=fund.groupby(["sym","day"]).rate.sum()
def perp(sym):
    rows=[]
    for f in sorted(glob.glob(f"/home/user/labo/data/data/futures/um/monthly/klines/{sym}/1d/*.zip")):
        z=zipfile.ZipFile(f); t=z.read(z.namelist()[0]).decode()
        for l in t.splitlines():
            p=l.split(",")
            if p[0].isdigit(): rows.append((pd.Timestamp(int(p[0]),unit="ms"),float(p[2]),float(p[4])))
    return pd.DataFrame(rows,columns=["d","h","c"]).set_index("d")
res=[]
for x in L:
    lt=pd.Timestamp(x["t"],unit="ms").normalize()
    for sym in [x["tok"]+"USDT","1000"+x["tok"]+"USDT"]:
        p=perp(sym)
        if len(p)==0: continue
        p=p[p.index>=lt+pd.Timedelta(days=1)]
        if len(p)<31: break
        e=p.c.iloc[0]; d0=p.index[0]
        for H in (7,30):
            seg=p.iloc[1:H+1]
            hit=(seg.h/e-1>=1.0)
            if hit.any(): px=e*2.0; end=seg.index[hit.values.argmax()]
            else: px=seg.c.iloc[-1]; end=seg.index[-1]
            f=FD.get(sym,pd.Series(dtype=float)); f=f[(f.index>d0)&(f.index<=end)].sum() if len(f) else 0
            res.append(dict(tok=x["tok"],an=d0.year,H=H,retard_j=(d0-lt).days,r=-(px/e-1)+f-0.002,funding=f,stop=bool(hit.any())))
        break
df=pd.DataFrame(res); df.to_csv("/home/user/labo/listing_short.csv",index=False)
for H in (7,30):
    d=df[df.H==H]
    print(f"H={H}j n={len(d)} moyenne {d.r.mean()*100:.1f}% médiane {d.r.median()*100:.1f}% gagnants {(d.r>0).mean()*100:.0f}% stops {d.stop.sum()} funding moyen {d.funding.mean()*100:.2f}%")
    print("  par an:",{y:(len(g),round(g.r.mean()*100,1),round((g.r>0).mean()*100)) for y,g in d.groupby("an")})
    print("  retard médian (jours après listing):",d.retard_j.median())
