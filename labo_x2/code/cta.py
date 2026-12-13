"""Piste 4 : suivi de tendance lent multi-marchés (style CTA).
Règles fixées AVANT de regarder (littérature Moskowitz/Hurst) : signal = moyenne des signes
des rendements 20/60/120/250 jours ; taille = volatilité cible 10 %/an par marché (vol 60 j) ;
rééquilibrage chaque vendredi ; frais = spread à chaque changement + financement de nuit."""
import pandas as pd, numpy as np, json, glob, os, sys
D="/home/user/labo/data"
def fred(s, inv=False):
    x=pd.read_csv(f"{D}/fred/{s}.csv",index_col=0,parse_dates=True).iloc[:,0]
    x=pd.to_numeric(x,errors="coerce").dropna(); x=x[x>0]
    return 1/x if inv else x
M={}  # nom -> (série de prix, spread aller %, financement %/an)
for s,inv in [("DEXUSEU",0),("DEXJPUS",1),("DEXUSUK",0),("DEXCAUS",1),("DEXSZUS",1),("DEXUSAL",0),("DEXUSNZ",0),("DEXNOUS",1),("DEXSDUS",1)]:
    M[s]=(fred(s,inv),0.01,1.0)
for s,inv in [("DEXMXUS",1),("DEXSIUS",1),("DEXKOUS",1),("DEXSFUS",1),("DEXBZUS",1),("DEXINUS",1)]:
    M[s]=(fred(s,inv),0.06,3.0)
for s in ["NASDAQCOM","NIKKEI225","SP500","DJIA"]: M[s]=(fred(s),0.02,2.5)
for s in ["DCOILWTICO","DCOILBRENTEU"]: M[s]=(fred(s),0.04,2.5)
M["DHHNGSP"]=(fred("DHHNGSP"),0.15,2.5)
for s,dur in [("DGS10",8),("DGS2",1.9),("DGS30",17)]:
    y=pd.to_numeric(pd.read_csv(f"{D}/fred/{s}.csv",index_col=0,parse_dates=True).iloc[:,0],errors="coerce").dropna()
    M["OBLIG_"+s]=((1-dur*y.diff().fillna(0)/100).cumprod(),0.02,1.5)
for f in sorted(glob.glob(f"{D}/spot1d/*.json")):
    k=json.load(open(f)); s=pd.Series([r[4] for r in k],index=pd.to_datetime([r[0] for r in k],unit="ms"))
    M[os.path.basename(f)[:-5]]=(s,0.10,10.0)   # crypto : frais taker ~0,05 % x2 + funding moyen ~10 %/an

def run(prices, spread, fin, shuffle=False, seed=0):
    p=prices.copy()
    p=p[~p.index.duplicated()].asfreq("B").ffill() if not p.index.dayofweek.max()>4 else p.asfreq("D").ffill()
    r=p.pct_change().fillna(0).clip(-0.5,0.5)
    if shuffle:
        rng=np.random.default_rng(seed); r=pd.Series(rng.permutation(r.values),index=r.index); p=(1+r).cumprod()
    sig=sum(np.sign(p/p.shift(n)-1) for n in (20,60,120,250))/4
    per=252 if p.index.dayofweek.max()<=4 else 365
    vol=r.ewm(span=60).std()*np.sqrt(per)
    w=(sig*0.10/vol).clip(-3,3)
    fri=p.index.dayofweek==4
    w=w.where(fri).ffill().shift(1).fillna(0)   # décidé le vendredi, appliqué dès le jour suivant
    cost=w.diff().abs().fillna(0)*spread/100 + w.abs()*fin/100/per
    net=w*r-cost
    return net[p.index>=p.index[0]+pd.Timedelta(days=380)]

def portfolio(shuffle=False,seed=0,only=None):
    rets={}
    for n,(s,sp,fi) in M.items():
        if only and not only(n): continue
        x=run(s,sp,fi,shuffle,seed); x.index=x.index.normalize(); rets[n]=x.resample("D").sum()
    df=pd.DataFrame(rets).fillna(0)
    active=(df!=0).sum(1).clip(lower=1)
    port=df.sum(1)/np.sqrt(active)*1.0   # vol cible portefeuille approx 10 %/an
    return port[port.index>="2000-01-01"]
def stats(x,label):
    m=(1+x).resample("ME").prod()-1
    yrs=len(x)/365
    tot=(1+x).prod(); cagr=tot**(1/yrs)-1
    vol=x.std()*np.sqrt(365); eq=(1+x).cumprod(); dd=(eq/eq.cummax()-1).min()
    return dict(label=label,cagr=round(cagr*100,2),vol=round(vol*100,1),sharpe=round(cagr/vol,2) if vol else 0,
                maxdd=round(dd*100,1),mois_pos=round((m>0).mean()*100,1),meilleur_mois=round(m.max()*100,1),pire_mois=round(m.min()*100,1))
if __name__=="__main__":
    out={}
    p=portfolio()
    for a,b in [("2000","2009"),("2010","2016"),("2017","2021"),("2022","2026")]:
        out[f"{a}-{b}"]=stats(p[a:b],f"{a}-{b}")
    out["tout"]=stats(p,"2000-2026")
    out["crypto_seule_2018-26"]=stats(portfolio(only=lambda n:n.endswith("USDT"))["2018":],"crypto")
    out["hors_crypto"]=stats(portfolio(only=lambda n:not n.endswith("USDT")),"hors crypto")
    sh=[stats(portfolio(True,s),"mélangé")["sharpe"] for s in range(5)]
    out["prix_melanges_sharpe"]=sh
    p.to_csv("/home/user/labo/cta_daily.csv")
    json.dump(out,open("/home/user/labo/cta_res.json","w"),indent=1)
    for k,v in out.items(): print(k,v)
