"""Chances de faire x2 en 30 jours et de tout perdre, selon le levier, pour chaque piste.
Méthode : toutes les fenêtres réelles de 30 jours de la période HORS ÉCHANTILLON (pas de tirage inventé),
capital mis à jour chaque jour ; « tout perdre » = capital <= 10 % du départ (le courtier liquide avant 0).
Les liquidations à l'intérieur d'une journée ne sont pas vues : la réalité est un peu PIRE que ces chiffres."""
import pandas as pd,numpy as np,json
def windows(daily,lev,days=30):
    r=daily.values*lev; out=[]
    for s in range(0,len(r)-days):
        eq=1.0; dead=False
        for x in r[s:s+days]:
            eq*=1+x
            if eq<=0.10: dead=True; eq=0.0; break
        out.append((eq,dead))
    eq=np.array([o[0] for o in out]); dead=np.array([o[1] for o in out])
    return dict(levier=lev,x2=round((eq>=2).mean()*100,1),ruine=round(dead.mean()*100,1),
                perte_50=round((eq<=0.5).mean()*100,1),mediane=round(float(np.median(eq))*300),fenetres=len(eq))
R={}
def go(name,daily,levs):
    R[name]=[windows(daily,l) for l in levs]
    for x in R[name]: print(name,x)
import json as js
k=js.load(open("data/spot1d/BTCUSDT.json")); btc=pd.Series([r[4] for r in k],index=pd.to_datetime([r[0] for r in k],unit="ms")).pct_change().dropna()
go("Témoin : acheter BTC et attendre (2023-26)",btc["2023":],[1,2,5,10,20])
cta=pd.read_csv("cta_daily.csv",index_col=0,parse_dates=True).iloc[:,0]
go("Piste 4 : tendance lente 41 marchés (2022-26)",cta["2022":],[1,3,5,10])
import sys; sys.path.insert(0,"code")
carry=pd.read_csv("carry_grands_lp1.csv",index_col=0,parse_dates=True).iloc[:,0]
go("Piste 1 : portage financement grandes cryptos (2023-26)",carry,[1,3,5,10])
# Piste 3 : vendre les nouveaux listings — on reconstruit un rendement journalier :
# chaque trade de 30 j réparti sur ses jours, mise = 1/3 du capital par trade (max 3 en même temps)
ls=pd.read_csv("listing_short.csv"); ls=ls[(ls.H==30)&(ls.retard_j<=3)&(ls.an>=2023)]
L=js.load(open("listings.json")); lt={x["tok"]:pd.Timestamp(x["t"],unit="ms").normalize() for x in L}
idx=pd.date_range("2023-01-01","2026-11-30"); daily=pd.Series(0.0,index=idx)
for _,t in ls.iterrows():
    d0=lt[t.tok]+pd.Timedelta(days=int(t.retard_j)); days=pd.date_range(d0+pd.Timedelta(days=1),periods=30)
    daily[daily.index.isin(days)]+=t.r/30/3
go("Piste 3 : vendre les nouveaux listings (2023-26, 1/3 du capital par trade)",daily,[1,2,3,5])
json.dump(R,open("mc_res.json","w"),indent=1,ensure_ascii=False)
