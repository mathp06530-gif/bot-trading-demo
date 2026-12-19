"""Backtest « chasse aux liquidités » (stratégie MoonX de Mathis), bougies 1 min Binance perps + OI 5 min."""
import numpy as np, pandas as pd, sys, json
W="/home/user/labo/work/"
def charge(s):
    k=pd.read_pickle(W+f"{s}_1m.pkl"); m=pd.read_pickle(W+f"{s}_oi.pkl")
    return k, m

def niveaux(k):
    """Niveaux : plus haut/bas des sessions (heure de Paris) + equal highs/lows 15 min (écart < 0,05 %)."""
    t=pd.to_datetime(k.t.values,unit='ms',utc=True).tz_convert('Europe/Paris')
    mins=t.hour*60+t.minute
    sess=np.full(len(k),-1)
    sess[(mins>=60)&(mins<540)]=0; sess[(mins>=540)&(mins<930)]=1; sess[(mins>=930)&(mins<1320)]=2
    day=(t.normalize().asi8//10**6)
    df=pd.DataFrame({'day':day,'s':sess,'h':k.h.values,'l':k.l.values,'t':k.t.values})
    df=df[df.s>=0]
    g=df.groupby(['day','s']).agg(h=('h','max'),l=('l','min'),fin=('t','max'))
    lv=[]
    for (d,s),r in g.iterrows():
        a=r.fin+60000
        lv.append((a,a+86400000,r.h,+1,'session')); lv.append((a,a+86400000,r.l,-1,'session'))
    # equal highs/lows 15 min
    q=k.set_index(pd.to_datetime(k.t,unit='ms')).resample('15min').agg({'h':'max','l':'min'}).dropna()
    qt=q.index.as_unit('ms').asi8; H=q.h.values; L=q.l.values
    ph=[i for i in range(2,len(q)-2) if H[i]>=H[i-2:i+3].max()]
    pl=[i for i in range(2,len(q)-2) if L[i]<=L[i-2:i+3].min()]
    for P,arr,sd in ((ph,H,+1),(pl,L,-1)):
        for a_i,i in enumerate(P):
            for j in P[a_i+1:]:
                if j-i>192: break                       # 48 h
                if abs(arr[j]/arr[i]-1)<0.0005:
                    lvl=max(arr[i],arr[j]) if sd>0 else min(arr[i],arr[j])
                    seg=arr[i+1:j]
                    if (sd>0 and seg.size and seg.max()>lvl) or (sd<0 and seg.size and seg.min()<lvl): continue
                    a=qt[j]+3*900000                   # pivot confirmé 2 bougies 15 min après
                    lv.append((a,a+86400000,lvl,sd,'egaux'))
    return lv

def signaux(k,m,lv,brk_min=0.0010,brk_max=0.0035,oi_min=0.015,vol_mult=2.5,sl_buf=0.0008,reint=5):
    t=k.t.values; o=k.o.values; h=k.h.values; l=k.l.values; c=k.c.values; v=k.v.values
    sma=pd.Series(v).rolling(20).mean().shift(1).values
    mt=m.t.values; moi=m.oi.values
    out=[]; t0=t[0]
    for a,e,L,sd,typ in lv:
        i=np.searchsorted(t,a); j=np.searchsorted(t,e)
        if i>=len(t) or j<=i: continue
        seg=h[i:j]>=L if sd>0 else l[i:j]<=L
        if not seg.any(): continue
        i0=i+int(seg.argmax())
        if i0+reint+2>=len(t): continue
        # cassure de +0,10 % en moins de 3 bougies
        ib=None
        for x in range(i0,i0+3):
            if (sd>0 and h[x]>=L*(1+brk_min)) or (sd<0 and l[x]<=L*(1-brk_min)): ib=x;break
        info=dict(typ=typ,sd=sd,t=int(t[i0]))
        if ib is None: out.append({**info,'raison':'cassure<0,10%'}); continue
        # volume
        vr=max(v[i0:ib+1])/sma[i0] if sma[i0]>0 else 0
        # réintégration : clôture de l'autre côté du niveau en moins de 5 min après le 1er passage
        jr=None
        for x in range(ib,i0+reint):
            if (sd>0 and c[x]<L) or (sd<0 and c[x]>L): jr=x;break
        # OI : instantané avant le passage -> instantané après la bougie de cassure
        p0=np.searchsorted(mt,t[i0],'right')-1; p1=np.searchsorted(mt,t[ib]+60000,'left')
        if p0<0 or p1>=len(mt): continue
        doi=moi[p1]/moi[p0]-1
        ent=max(jr+1 if jr is not None else 10**12, np.searchsorted(t,mt[p1]))
        info.update(vr=float(vr),doi=float(doi))
        if jr is None: out.append({**info,'raison':'pas de réintégration'}); continue
        if ent>=len(t)-1: continue
        ext=h[i0:ent].max() if sd>0 else l[i0:ent].min()
        exc=ext/L-1 if sd>0 else 1-ext/L
        info.update(exc=float(exc))
        if exc>brk_max: out.append({**info,'raison':'cassure>0,35%'}); continue
        # prix encore du bon côté au moment de l'entrée
        if (sd>0 and o[ent]>=L) or (sd<0 and o[ent]<=L): out.append({**info,'raison':'prix repassé'}); continue
        sl=ext*(1+sl_buf) if sd>0 else ext*(1-sl_buf)
        info.update(i=int(ent),entree=float(o[ent]),sl=float(sl),sl_pct=float(abs(sl/o[ent]-1)),niveau=float(L))
        ok_vol = vol_mult is None or vr>vol_mult
        ok_oi = oi_min is None or doi<=-oi_min
        info['raison']='OK' if ok_vol and ok_oi else ('volume' if not ok_vol else 'OI')
        out.append(info)
    return out

def simule(k,i,sd,sl,tp1=0.0045,tp2=0.010,be=0.0015,frais=0.0012,maxh=1440):
    """Vente (sd=+1 : chasse haussière -> SHORT) ou achat (sd=-1 -> LONG). Retour : gain net en % du prix, issue."""
    o=k.o.values;h=k.h.values;l=k.l.values;c=k.c.values
    e=o[i]; d=-1 if sd>0 else 1            # sens du trade
    T1=e*(1+d*tp1); T2=e*(1+d*tp2); S=sl; moit=False; acq=0.0
    for x in range(i,min(i+maxh,len(o))):
        adv = h[x]>=S if d<0 else l[x]<=S
        if adv:                             # stop d'abord si même bougie (prudent)
            r=d*(S/e-1); return (acq+ (0.5 if moit else 1)*r - frais), ('BE' if moit else 'SL')
        if not moit and (l[x]<=T1 if d<0 else h[x]>=T1):
            moit=True; acq=0.5*tp1; S=e*(1+d*be)
            if (h[x]>=S if d<0 else l[x]<=S) and not (l[x]<=T2 if d<0 else h[x]>=T2):
                pass                        # même bougie : on ne sait pas, on laisse continuer à la suivante
        if moit and (l[x]<=T2 if d<0 else h[x]>=T2):
            return acq+0.5*tp2-frais,'TP2'
    r=d*(c[min(i+maxh,len(o))-1]/e-1)
    return acq+(0.5 if moit else 1)*r-frais,'temps'
