from commun import ANCIEN, ICI, UNION
import pandas as pd,numpy as np
from exam import X,R,st,D1
K=X[X.type.isin(['ouverture_bithumb','ouverture_upbit'])].sort_values('t')
def dedup(g):
    keep=[];last={}
    for r in g.itertuples():
        if r.sym in last and r.t-last[r.sym]<pd.Timedelta('48h'): keep.append(False)
        else: keep.append(True);last[r.sym]=r.t
    return g[keep]
def ligne(g,h=1440,sl=.2,f=.003):
    r,j=R(g,h,-1,sl,f); w=r.groupby(r.index.floor('7D')).mean()
    return f'baisse {j*100:.0f}% '+st(r)+f' | semaines {len(w)} t{w.mean()/w.std()*len(w)**.5:.1f}'
for dl in(1,5,15):
    g=dedup(K[K.delai==dl]); print('retard',dl,'\n choix ',ligne(g[g.t<D1]),'\n EXAM  ',ligne(g[g.t>=D1]))
g=dedup(K[K.delai==5]);e=g[g.t>=D1]
print('tout 2020-26',ligne(g))
for sl in(.1,.15,.2,.25,.3,None): print('stop',sl,'choix',ligne(g[g.t<D1],sl=sl),'\n          exam',ligne(e,sl=sl))
print('frais 0.6',ligne(e,f=.006)); print('tenue 4h stop20',ligne(e,240))
v=g.assign(r1440=g.r1440-g.b1440);print('par an',{y:(len(z),round((R(z,1440,-1,.2)[0]).mean()*100,2),round((z.r1440<0).mean()*100)) for y,z in g.groupby(g.t.dt.year)})
print('Bithumb hors Upbit (independant), exam:',ligne(dedup(X[(X.type=='ouverture_bithumb')&(X.delai==5)&(X.t>=D1)].pipe(lambda b:b[[not ((K.type=='ouverture_upbit')&(K.sym==s)&((K.t-t).abs()<pd.Timedelta('48h'))).any() for s,t in zip(b.sym,b.t)]]))))
# temoin : memes cryptos, dates au hasard a +-10 a 90 jours, meme stop, bougies 4 h
rng=np.random.default_rng(1)
for nom,q in(('choix',g[g.t<D1]),('exam',e)):
    a=[];b=[]
    for r in q.itertuples():
        try:x=pd.read_pickle(f'{UNION}/4h/{r.sym}.pkl')
        except Exception: continue
        dd=(x.index-r.t).days; x=x[(x.volume>0)]; dd=(x.index-r.t).days.values
        i=np.flatnonzero((abs(dd)>=10)&(abs(dd)<=90)&(np.arange(len(x))<len(x)-6))
        if len(i)<20: continue
        i=rng.choice(i,100);o=x.open.values;hi=x.high.values
        for k in i:
            z=o[k+6]/o[k]-1;a.append(z<0);b.append((-.21 if hi[k:k+6].max()/o[k]-1>=.2 else -z)-.003)
    print('temoin',nom,f'baisse {np.mean(a)*100:.0f}% net {np.mean(b)*100:+.2f}')
# simulation : 25 % du compte par vente coreenne, compte entier par achat Coinbase, sans levier
c=X[(X.type=='ouverture_coinbase')&(X.delai==1)&(X.t>=D1)]
rk,_=R(e,1440,-1,.2);rc,_=R(c,15,1,None)
for n,s in(('Coree 25%',rk*.25),('Coinbase 100%',rc),('ensemble',pd.concat([rk*.25,rc]))):
    q=(1+s.sort_index()).cumprod();print(n,f'x{q.iloc[-1]:.2f} baisse max {(q/q.cummax()-1).min()*100:.0f}% ',{y:round(((1+z).prod()-1)*100) for y,z in s.groupby(s.index.year)})
    m=(1+s).groupby(s.index.tz_localize(None).to_period("W")).prod()-1;print('   semaines avec trade',len(m),'positives',round((m>0).mean()*100),'mediane',round(m.median()*100,2),'max',round(m.max()*100,1))
