"""Nouvelles pistes jamais testées dans le projet, sur TOUS les perpétuels USDT de Binance depuis 2020
(y compris ceux supprimés depuis : pas de biais du survivant).
N1 « coincés à la baisse » : financement très négatif (les vendeurs paient) -> ACHETER le perpétuel,
   on ENCAISSE le financement en plus d'un éventuel rebond (squeeze).
N2 « momentum entre cryptos » : chaque lundi, acheter les 10 plus fortes hausses sur 4 semaines et vendre
   les 10 plus faibles (ou l'inverse : choix fait sur 2020-22 seulement).
Frais 0,1 % par ordre (taker) + financement réel. Jugé sur 2023-26 ; contrôle au hasard."""
import pandas as pd,numpy as np,glob,zipfile,os,json
B="/home/user/labo/data/data/futures/um/monthly/klines"
def load():
    if os.path.exists("/home/user/labo/perp_all.pkl"): return pd.read_pickle("/home/user/labo/perp_all.pkl")
    rows=[]
    for d in glob.glob(f"{B}/*"):
        s=os.path.basename(d)
        for f in glob.glob(f"{d}/1d/*.zip"):
            try: z=zipfile.ZipFile(f); t=z.read(z.namelist()[0]).decode()
            except Exception: continue
            for l in t.splitlines():
                p=l.split(",")
                if p[0].isdigit(): rows.append((pd.Timestamp(int(p[0]),unit="ms"),s,float(p[4]),float(p[7])))
    df=pd.DataFrame(rows,columns=["day","sym","c","qv"]).drop_duplicates(["day","sym"]); df.to_pickle("/home/user/labo/perp_all.pkl"); return df
px=load()
C=px.pivot(index="day",columns="sym",values="c"); QV=px.pivot(index="day",columns="sym",values="qv")
fund=pd.read_pickle("/home/user/labo/funding.pkl"); fund["day"]=fund.t.dt.floor("D")
F=fund.groupby(["day","sym"]).rate.sum().unstack().reindex(index=C.index,columns=C.columns).fillna(0)
R=C.pct_change(fill_method=None)
live=(C!=C.shift(1))&C.notna()&(QV>2e6)           # cotation vivante et > 2 M$ échangés la veille
LIVE=live.shift(1).fillna(False).astype(bool)
def stats(r,per=52):
    r=r.dropna(); m=(1+r).resample("ME").prod()-1; eq=(1+r).cumprod()
    return dict(an=round(((1+r).prod()**(per/max(len(r),1))-1)*100,1),maxdd=round((eq/eq.cummax()-1).min()*100,1),
                mois_pos=round((m>0).mean()*100),par_an={int(y):round(((1+v).prod()-1)*100,1) for y,v in r.groupby(r.index.year)})
# ---------- N1 ----------
def n1(thr,H,start,end,rand=False,seed=0):
    rng=np.random.default_rng(seed)
    past=F.rolling(3,min_periods=3).mean().shift(1)
    trades=[]
    days=C.index[(C.index>=start)&(C.index<=end)]
    for d in days[::H]:
        i=C.index.get_loc(d)
        ok=LIVE.loc[d]&past.loc[d].notna()
        sel=past.loc[d][ok]; sel=sel[sel<thr]
        if rand and len(sel): sel=pd.Series(index=rng.choice(ok[ok].index,len(sel),replace=False),dtype=float)
        for s in sel.index[:10]:
            seg=slice(i,i+H)
            r=(1+R[s].iloc[seg].fillna(0)).prod()-1
            f=-F[s].iloc[seg].sum()          # long : reçoit quand le financement est négatif
            trades.append((d,max(r+f-0.002,-1)))
    t=pd.DataFrame(trades,columns=["d","r"])
    return t
res={}
best=None
for thr in (-0.001,-0.003,-0.006):
    for H in (3,7):
        t=n1(thr,H,"2020-01-01","2022-12-31")
        res[f"N1 appr seuil {thr*100:.1f}%/j H{H}"]=dict(n=len(t),moy=round(t.r.mean()*100,2) if len(t) else None,gagnants=round((t.r>0).mean()*100) if len(t) else None)
        if len(t)>20 and (best is None or t.r.mean()>best[0]): best=(t.r.mean(),thr,H)
_,thr,H=best
t=n1(thr,H,"2023-01-01","2026-11-30"); tr=n1(thr,H,"2023-01-01","2026-11-30",rand=True)
res["N1 HORS ÉCHANTILLON"]=dict(seuil=thr,H=H,n=len(t),moy=round(t.r.mean()*100,2),mediane=round(t.r.median()*100,2),gagnants=round((t.r>0).mean()*100),
    par_an={int(y):(len(g),round(g.r.mean()*100,2)) for y,g in t.groupby(t.d.dt.year)},controle_hasard_moy=round(tr.r.mean()*100,2))
t.to_csv("/home/user/labo/n1_trades.csv",index=False)
# ---------- N2 ----------
def n2(look,sign,start,end,N=10,rand=False,seed=0):
    rng=np.random.default_rng(seed)
    mom=C/C.shift(look)-1
    mon=C.index[(C.index.dayofweek==0)&(C.index>=start)&(C.index<=end)]
    out=[]
    for d in mon:
        i=C.index.get_loc(d); ok=LIVE.loc[d]&mom.shift(1).loc[d].notna()
        m=mom.shift(1).loc[d][ok]
        if len(m)<3*N: continue
        if rand: m=pd.Series(rng.permutation(m.values),index=m.index)
        top=m.nlargest(N).index; bot=m.nsmallest(N).index
        seg=slice(i,i+7)
        rl=((1+R[top].iloc[seg].fillna(0)).prod()-1-F[top].iloc[seg].sum()).clip(lower=-1).mean()
        rs=(-( (1+R[bot].iloc[seg].fillna(0)).prod()-1)+F[bot].iloc[seg].sum()).clip(lower=-1).mean()
        out.append((d,sign*(rl-rs)/2 - 0.004/2))   # 2 jambes, 4 ordres x 0,1 %
    return pd.Series(dict(out))
grid={}
for look in (7,28):
    for sign in (1,-1):
        grid[(look,sign)]=stats(n2(look,sign,"2020-01-01","2022-12-31"))["an"]
        res[f"N2 appr {look}j {'momentum' if sign>0 else 'retour'}"]=grid[(look,sign)]
look,sign=max(grid,key=grid.get)
s=n2(look,sign,"2023-01-01","2026-11-30"); s.to_csv("/home/user/labo/n2_weekly.csv")
res["N2 HORS ÉCHANTILLON"]=dict(look=look,sens="momentum" if sign>0 else "retour",**stats(s),
    controle_hasard=stats(n2(look,sign,"2023-01-01","2026-11-30",rand=True))["an"])
for k,v in res.items(): print(k,v)
json.dump(res,open("/home/user/labo/nouvelles_res.json","w"),indent=1,ensure_ascii=False,default=str)
