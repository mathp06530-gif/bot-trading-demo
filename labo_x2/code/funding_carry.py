"""Piste 1 : portage des taux de financement (achat spot + vente perpétuel, même quantité).
Chaque jour 00:00 UTC on regarde la moyenne du financement des 3 jours PASSÉS ; on entre sur les K
meilleures si > seuil ; on sort si < seuil de sortie. Gains = financement réellement versé + écart
spot/perp (clôtures journalières). Frais : 0,25 % par entrée et par sortie (2 jambes taker + glissement)."""
import pandas as pd,numpy as np,glob,zipfile,io,os,json,sys
B="/home/user/labo/data/data"
def kl(path):
    out={}
    for f in glob.glob(path):
        try:
            z=zipfile.ZipFile(f); t=z.read(z.namelist()[0]).decode()
        except Exception: continue
        for line in t.splitlines():
            p=line.split(",")
            if not p[0].isdigit(): continue
            ts=int(p[0]); ts=ts//1000 if ts>1e14 else ts
            out[pd.Timestamp(ts,unit="ms").normalize()]=(float(p[2]),float(p[4]))
    return out
def load():
    if os.path.exists("/home/user/labo/carry_px.pkl"): return pd.read_pickle("/home/user/labo/carry_px.pkl")
    rows=[]
    for d in glob.glob(f"{B}/futures/um/monthly/klines/*"):
        s=os.path.basename(d); base=s[4:] if s.startswith("1000") else s
        fp=kl(f"{d}/1d/*.zip"); sp=kl(f"{B}/spot/monthly/klines/{base}/1d/*.zip")
        mult=1000 if s.startswith("1000") else 1
        for day,(h,c) in fp.items():
            if day in sp: rows.append((day,s,c,h,sp[day][1]*mult))
    px=pd.DataFrame(rows,columns=["day","sym","fc","fh","sc"]); px.to_pickle("/home/user/labo/carry_px.pkl"); return px
px=load()
fund=pd.read_pickle("/home/user/labo/funding.pkl"); fund["day"]=fund.t.dt.floor("D")
F=fund.groupby(["day","sym"]).rate.sum().unstack()
FC=px.pivot(index="day",columns="sym",values="fc"); FH=px.pivot(index="day",columns="sym",values="fh"); SC=px.pivot(index="day",columns="sym",values="sc")
cols=[c for c in F.columns.intersection(FC.columns) if c.endswith('USDT')]; F=F[cols]; FC=FC[cols]; FH=FH[cols]; SC=SC[cols]
idx=F.index.intersection(FC.index); F=F.loc[idx]; FC=FC.reindex(idx); FH=FH.reindex(idx); SC=SC.reindex(idx)
PAST=F.rolling(3,min_periods=3).mean().shift(1)
A_F=F.fillna(0).values; A_P=PAST.values; A_FC=FC.values; A_FH=FH.values; A_SC=SC.values; DAYS=F.index; SYMS=list(F.columns)
def sim(K=5,ent=0.0003,sor=0.0001,cost=0.0025,lp=1,rand=False,seed=0,start=None,end=None):
    rng=np.random.default_rng(seed)
    hold={}; rets=[]; liq=0; trades=0
    for i in range(1,len(DAYS)):
        d1=DAYS[i]
        if start and d1<pd.Timestamp(start): continue
        if end and d1>pd.Timestamp(end): break
        past=A_P[i]
        ok=~np.isnan(A_FC[i-1])&~np.isnan(A_SC[i-1])&~np.isnan(A_FC[i])&~np.isnan(A_SC[i])&~np.isnan(past)&(A_FC[i]!=A_FC[i-1])&(A_SC[i]!=A_SC[i-1])
        pnl=0.0
        for j in list(hold):
            if not ok[j] or past[j]<sor: del hold[j]; pnl-=cost/K; trades+=1
        cand=np.where(ok&(past>ent))[0]
        cand=rng.permutation(cand) if rand else cand[np.argsort(-past[cand])]
        for j in cand:
            if len(hold)>=K: break
            if j not in hold: hold[j]=A_FC[i-1,j]; pnl-=cost/K; trades+=1
        for j in list(hold):
            sr=A_SC[i,j]/A_SC[i-1,j]-1; fr=A_FC[i,j]/A_FC[i-1,j]-1
            if A_FH[i,j]/hold[j]-1>1/lp-0.02:
                fliq=hold[j]*(1+1/lp-0.02)
                liq+=1; pnl+=(sr-(fliq/A_FC[i-1,j]-1)-cost)/K; del hold[j]; continue
            pnl+=(A_F[i,j]+sr-fr)/K
        rets.append((d1,pnl))
    r=pd.Series(dict(rets))
    return r*lp/(lp+1), liq, trades
def st(r):
    m=(1+r).resample("ME").prod()-1; eq=(1+r).cumprod()
    return dict(an=round(((1+r).prod()**(365/len(r))-1)*100,1), maxdd=round((eq/eq.cummax()-1).min()*100,1),
                mois_pos=round((m>0).mean()*100), meilleur_mois=round(m.max()*100,1), pire_mois=round(m.min()*100,1),
                par_an={y:round(((1+v).prod()-1)*100,1) for y,v in r.groupby(r.index.year)})
if __name__=="__main__":
    res={}
    # 1) choix des réglages sur 2020-2022 seulement
    grid=[]
    for K in (1,3,5,10):
        for ent in (0.0003,0.0006,0.001):
            r,l,t=sim(K,ent,ent/3,end="2022-12-31"); s=st(r); grid.append((s["an"],K,ent,s)); print("APPRENTISSAGE",K,ent,s["an"],s["maxdd"],l,t,flush=True)
    best=max(grid,key=lambda x:x[0]); K,ent=best[1],best[2]
    res["reglage_choisi_2020_22"]=dict(K=K,seuil=ent,an=best[0])
    for lp in (1,2,3):
        r,l,t=sim(K,ent,ent/3,lp=lp,start="2023-01-01"); res[f"hors_echantillon_2023_26_levier_perp_{lp}"]=dict(st(r),liquidations=l,ordres=t)
        r.to_csv(f"/home/user/labo/carry_oos_lp{lp}.csv")
    r,l,t=sim(K,ent,ent/3,rand=True,start="2023-01-01"); res["controle_hasard_2023_26"]=st(r)
    for k,v in res.items(): print(k,v)
    json.dump(res,open("/home/user/labo/carry_res.json","w"),indent=1,default=str)
