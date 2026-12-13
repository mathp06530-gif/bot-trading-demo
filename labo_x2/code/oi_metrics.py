"""Piste 5 : données hors graphique (open interest, ratio acheteurs/vendeurs des comptes, gros traders,
volume agressif). Hypothèses fixées à l'avance, seuils choisis sur 2022-2023, jugés sur 2024-2026,
contrôle prix mélangés. Horizon 4 h et 24 h, frais 0,1 % aller-retour (taker perp x2)."""
import pandas as pd,numpy as np,glob,zipfile,io,json
def metrics(sym):
    fs=sorted(glob.glob(f"/home/user/labo/data/data/futures/um/daily/metrics/{sym}/*.zip")); dfs=[]
    for f in fs:
        z=zipfile.ZipFile(f); dfs.append(pd.read_csv(io.BytesIO(z.read(z.namelist()[0]))))
    m=pd.concat(dfs); m["t"]=pd.to_datetime(m.create_time); m=m.set_index("t").sort_index()
    m=m[~m.index.duplicated()]
    return m.drop(columns=["create_time","symbol"]).apply(pd.to_numeric,errors="coerce").resample("1h").last()
def price(sym):
    k=json.load(open(f"/home/user/labo/data/spot1h/{sym}.json"))
    return pd.Series([r[4] for r in k],index=pd.to_datetime([r[0] for r in k],unit="ms"))
res={}
for sym in ["BTCUSDT","ETHUSDT","SOLUSDT"]:
    m=metrics(sym); p=price(sym).reindex(m.index).ffill()
    X=pd.DataFrame(index=m.index)
    X["oi_chg24"]=m.sum_open_interest.pct_change(24)
    X["oi_chg4"]=m.sum_open_interest.pct_change(4)
    X["px_chg24"]=p.pct_change(24); X["px_chg4"]=p.pct_change(4)
    X["ls_comptes"]=m.count_long_short_ratio
    X["ls_gros"]=m.sum_toptrader_long_short_ratio
    X["taker"]=m.sum_taker_long_short_vol_ratio.rolling(4).mean()
    sigs={
     "H1 OI monte fort + prix monte -> vendre": (X.oi_chg24, X.px_chg24>0, -1),
     "H2 OI chute fort (liquidations) -> acheter si prix baisse": (-X.oi_chg4, X.px_chg4<0, +1),
     "H3 trop de comptes acheteurs -> vendre": (X.ls_comptes, True, -1),
     "H3b trop de comptes vendeurs -> acheter": (-X.ls_comptes, True, +1),
     "H4 gros traders acheteurs -> acheter": (X.ls_gros, True, +1),
     "H5 volume agressif acheteur -> suivre": (X.taker, True, +1),
     "H5b volume agressif acheteur -> contre": (X.taker, True, -1),
    }
    for H in (4,24):
        fwd=p.shift(-H)/p-1
        for name,(score,cond,side) in sigs.items():
            tr=score[:"2023-12-31"]; thr=tr.quantile(0.95)   # 5 % des cas les plus extrêmes, seuil fixé sur 2022-23
            def ev(mask_period, fw):
                s=score[mask_period]; c=cond if isinstance(cond,bool) else cond[mask_period]
                sel=(s>thr)&c
                # 1 trade max par fenêtre H (pas de chevauchement)
                idx=sel[sel].index; keep=[];last=None
                for t in idx:
                    if last is None or t>=last+pd.Timedelta(hours=H): keep.append(t); last=t
                r=side*fw.reindex(keep).dropna()-0.001
                return len(r), r.mean() if len(r) else np.nan, (r>0).mean() if len(r) else np.nan
            per_tr=score.index<pd.Timestamp("2024-01-01"); per_te=~per_tr
            n1,m1,w1=ev(per_tr,fwd); n2,m2,w2=ev(per_te,fwd)
            # prix mélangés : rendements futurs permutés
            rng=np.random.default_rng(0); sh=[]
            for k in range(20):
                f2=pd.Series(rng.permutation(fwd.values),index=fwd.index); sh.append(ev(per_te,f2)[1])
            res[f"{sym} {H}h {name}"]=dict(appr_n=n1,appr_moy=round(m1*100,3),test_n=n2,test_moy=round(m2*100,3),test_gagnants=round(w2*100,1),melange_moy=round(np.nanmean(sh)*100,3),melange_p95=round(np.nanpercentile(sh,95)*100,3))
for k,v in res.items(): print(k,v)
json.dump(res,open("/home/user/labo/oi_res.json","w"),indent=1)
