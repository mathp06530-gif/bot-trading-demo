import pandas as pd, numpy as np
d=pd.read_pickle('/home/user/labo/work/trades.pkl'); d=d[d.raison.isin(['OK','volume','OI'])]
d['an']=pd.to_datetime(d.t,unit='ms').dt.year; d['R']=d.net/d.sl_pct
def st(x):
    if len(x)==0: return 'n=0'
    w=(x.issue.isin(['TP2','BE'])|(x.net>0)).mean()
    return f"n={len(x):5d} net={x.net.mean()*100:+.3f}%/trade R={x.R.mean():+.2f} gagnants={(x.net>0).mean()*100:4.1f}% TP1 atteint={x.issue.isin(['TP2','BE']).mean()*100:4.1f}% TP2={ (x.issue=='TP2').mean()*100:4.1f}% hasard={x.hasard.mean()*100:+.3f}%"
b=d[d.tp2==0.010]
print("== RÈGLE EXACTE (OI<=-1,5 %, volume>2,5x, TP2 1,0 %)")
ex=b[(b.doi<=-0.015)&(b.vr>2.5)]
print(st(ex))
for s,g in ex.groupby('sym'): print(' ',s,st(g))
for tp in (0.009,0.012): x=d[(d.tp2==tp)&(d.doi<=-0.015)&(d.vr>2.5)]; print(' TP2',tp,st(x))
print("\n== Grille OI x volume (TP2 1 %)")
for oi in (None,-0.005,-0.01,-0.015,-0.02):
    for vm in (None,1.5,2.5,5):
        x=b
        if oi is not None: x=x[x.doi<=oi]
        if vm is not None: x=x[x.vr>vm]
        print(f"OI<={oi} vol>{vm}: ",st(x))
print("\n== Par type de niveau / sens (tout, TP2 1 %)")
for kk,g in b.groupby(['typ','sd']): print(kk,st(g))
print("\n== Par année (tout)"); 
for kk,g in b.groupby('an'): print(kk,st(g))
print("\n== Par année (OI<=-1 %)")
for kk,g in b[b.doi<=-0.01].groupby('an'): print(kk,st(g))
print("\n== Issues règle exacte",ex.issue.value_counts().to_dict(), 'SL moyen',round(ex.sl_pct.mean()*100,3))
print("== Issues tout",b.issue.value_counts(normalize=True).round(3).to_dict(),'SL moyen',round(b.sl_pct.mean()*100,3))
print("\n== Avant frais (tout):",round((b.net.mean()+0.0012)*100,3),'%  ; règle exacte:',round((ex.net.mean()+0.0012)*100,3))
print("\n== Par SL (tout)")
b2=b.assign(slb=pd.cut(b.sl_pct,[0,0.0025,0.0035,0.0045,0.006,1]))
for kk,g in b2.groupby('slb',observed=True): print(kk,st(g))
