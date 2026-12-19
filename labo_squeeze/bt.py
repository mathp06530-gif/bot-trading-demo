import numpy as np, pandas as pd, sys
from zoneinfo import ZoneInfo
PQ="/home/user/data/pq"
SYMS="BTC ETH SOL XRP DOGE BNB ADA AVAX LINK LTC SUI 1000PEPE TRX DOT BCH".split()
FEE=0.0005
def prep(s):
    p=s+"USDT"; k=pd.read_pickle(f"{PQ}/{p}_k.pkl"); f=pd.read_pickle(f"{PQ}/{p}_f.pkl"); m=pd.read_pickle(f"{PQ}/{p}_m.pkl")
    k=k[k.t>=pd.Timestamp("2021-12-01").value//10**6].reset_index(drop=True)
    tc=k.t.values+300000  # close time ms
    # OI stale by one bar: snapshot at open time of bar
    m=m.copy(); m["t"]=np.where(m.t<1e11,m.t*1000,m.t); mi=m.set_index("t").oi
    oi=mi.replace(0,np.nan).reindex(k.t.values).ffill(limit=3).values
    # last settled funding at bar close
    ft=f.t.values; fr=f.fr.values
    idx=np.searchsorted(ft,tc,side="right")-1
    frl=np.where(idx>=0,fr[np.clip(idx,0,None)],np.nan)
    tp=(k.h+k.l+k.c)/3; day=(k.t.values//86400000)
    df=pd.DataFrame({"d":day,"q":k.qv,"v":k.qv/tp})
    cq=df.groupby("d").q.cumsum().values; cv=df.groupby("d").v.cumsum().values
    vw=cq/cv
    cvd=(2*k.tbq-k.qv).rolling(3).sum().values
    dt=pd.to_datetime(tc,unit="ms",utc=True)
    mod=(dt.hour*60+dt.minute).values
    ny=dt.tz_convert(ZoneInfo("America/New_York")); nym=(ny.hour*60+ny.minute).values
    winfix=np.zeros(len(k),bool)
    for fx in (0,480,960):
        dd=(mod-fx+720)%1440-720
        winfix|=(dd>=-45)&(dd<=15)
    winus=(nym>=570)&(nym<=660)
    return dict(s=s,t=k.t.values,tc=tc,o=k.o.values,h=k.h.values,l=k.l.values,c=k.c.values,oi=oi,fr=frl,vw=vw,cvd=cvd,win=winfix|winus,ft=ft,frs=fr,year=dt.year.values)
def sh(a,n):
    r=np.full_like(a,np.nan,dtype=float); r[n:]=a[:-n]; return r
BASE=dict(r4lo=.04,r4hi=.08,rng30=.006,oilo=.08,oihi=.15,p2h=.005,fund=.00045,win=True,
          supp=12,vwd=.002,cvdbtc=5e6,cvdalt=1e6,arm=12,retest=12,tol=.0005,stopb=.006,
          tp1=.012,tp1f=.4,be=.0015,oist=-.01,maxh=288,use_oi=True,use_r4=True,use_rng=True,use_fund=True,use_cvd=True,use_supp=True,use_vw=True)
def run(D,P,rand=None):
    o,h,l,c,oi,vw=D["o"],D["h"],D["l"],D["c"],D["oi"],D["vw"]; n=len(c)
    r4=c/sh(c,48)-1; hh6=pd.Series(h).rolling(6).max().values; ll6=pd.Series(l).rolling(6).min().values
    rng=(hh6-ll6)/c; doi=oi/sh(oi,24)-1; p2=c/sh(c,24)-1
    with np.errstate(invalid="ignore"):
        W=P.get("persist",1)
        def ra(x): return pd.Series(x.astype(float)).rolling(W,min_periods=1).max().values>0 if W>1 else x
        setup=np.ones(n,bool)
        if P["use_r4"]: setup&=ra((r4>=P["r4lo"])&(r4<=P["r4hi"]))
        if P["use_rng"]: setup&=(rng<P["rng30"])
        if P["use_oi"]: setup&=ra((doi>=P["oilo"])&(doi<=P["oihi"])&(p2<P["p2h"]))
        if P["use_fund"]: setup&=D["fr"]>P["fund"]
        thr=P["cvdbtc"] if D["s"]=="BTC" else P["cvdalt"]
        supp=pd.Series(l).rolling(P["supp"]).min().shift(1).values
        trig=np.ones(n,bool)
        if P["use_supp"]: trig&=c<supp
        if P["use_vw"]: trig&=c<=vw*(1-P["vwd"])
        if P["use_cvd"]: trig&=D["cvd"]<=-thr
        if P["win"]: trig&=D["win"]
    if rand is not None: setup=rand
    out=[]; i=50; arm_until=-1; armi=-1
    sidx=np.flatnonzero(setup)
    nxt=0
    while True:
        # find next setup
        while nxt<len(sidx) and sidx[nxt]<i: nxt+=1
        if nxt>=len(sidx): break
        si=sidx[nxt]
        j=None
        for jj in range(si+1,min(si+P["arm"]+1,n)):
            if trig[jj] if rand is None else True: j=jj; break
        if j is None: i=si+1; continue
        k=None
        for kk in range(j+1,min(j+P["retest"]+1,n)):
            L=vw[kk-1]*(1-P["tol"])
            if h[kk]>=L: k=kk; e=max(L,o[kk]); break
        if k is None: i=j+1; continue
        stop=np.nanmax(h[max(si-6,0):k+1])*(1+P["stopb"]) if P.get("stopmode","top")=="top" else e*(1+P["stopb"])
        if not np.isfinite(stop) or stop<=e: i=k+1; continue
        sd=(stop-e)/e
        tp1=e*(1-P["tp1"]); rem=1.0; pnl=0.0; ph=1; st=0; xi=None; fund=0.0
        for b in range(k+1,min(k+P["maxh"],n)):
            # funding received by short at fixings inside bar
            for fx in np.flatnonzero((D["ft"]>D["t"][b])&(D["ft"]<=D["tc"][b])):
                fund+=rem*D["frs"][fx]
            if h[b]>=stop: pnl+=rem*(e-stop)/e; rem=0; xi=b; break
            if ph==1 and P.get("alerts") and l[b]>tp1:
                al=P["alerts"]; cut=False
                if "vwap" in al and c[b]>vw[b]*1.001: cut=True
                if "cvd" in al and D["cvd"][b]>=thr: cut=True
                if "oi" in al and oi[b]/oi[k]-1>=.02 and c[b]>=e: cut=True
                if cut: pnl+=rem*(e-c[b])/e; rem=0; xi=b; break
            if ph==1 and l[b]<=tp1:
                pnl+=P["tp1f"]*P["tp1"]; rem-=P["tp1f"]; ph=2; stop=e*(1-P["be"])
                continue
            if ph==2 and (D["tc"][b]//60000)%15==0 and b>=3:
                ch=oi[b]/oi[b-3]-1
                st = st+1 if (ch>P["oist"]) else 0
                if st>=2: pnl+=rem*(e-c[b])/e; rem=0; xi=b; break
        if rem>0:
            b=min(k+P["maxh"],n)-1; pnl+=rem*(e-c[b])/e; xi=b
        fee=2*FEE
        net=pnl-fee+fund
        out.append(dict(s=D["s"],t=pd.to_datetime(D["t"][k],unit="ms"),year=D["year"][k],e=e,sd=sd,gross=pnl,net=net,R=net/sd,tp1=ph==2,bars=xi-k))
        i=xi+1
    return out
