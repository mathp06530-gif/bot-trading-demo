from commun import ANCIEN, ICI, UNION
import pandas as pd,numpy as np,io,contextlib,warnings;warnings.filterwarnings('ignore')
with contextlib.redirect_stdout(io.StringIO()):
    from coree import g,e,X,R,st,D1,ligne,c
D3=pd.Timestamp('2026-12-01',tz='UTC')
print('exam sans decembre (financement complet):',ligne(e[e.t<D3]));print('decembre seul:',ligne(e[e.t>=D3]))
# simulation a exposition plafonnee : 25 % par vente, 4 positions au plus
def sim(q,part=.25,maxi=4,cb=None):
    ev=[]
    q=q.sort_values('t');ouv=[];cap=1.;H=[];pris=0
    r=pd.Series(np.where(q.hi1440>=.2,-.21,-q.r1440)-.003,index=q.index)
    L=[(t,0,x,part) for t,x in zip(q.t,r)]+([(t,1,x,1.) for t,x in cb] if cb is not None else [])
    for t,k,x,p in sorted(L,key=lambda z:z[0]):
        for o in sorted([o for o in ouv if o[0]<=t]): cap+=o[1];ouv.remove(o);H.append((o[0],cap))
        if k==0:
            if len(ouv)>=maxi: continue
            ouv.append((t+pd.Timedelta('1D'),cap*p*x));pris+=1
        else: cap*=1+x*max(0,1-part*len(ouv));H.append((t,cap))
    for o in sorted(ouv): cap+=o[1];H.append((o[0],cap))
    s=pd.Series([h[1] for h in H],index=[h[0] for h in H]);w=s.resample('W').last().ffill().pct_change().dropna()
    return f'x{cap:.2f} pire baisse {(s/s.cummax()-1).min()*100:.0f}% trades {pris} semaine mediane {w.median()*100:+.2f} moyenne {w.mean()*100:+.2f} meilleure {w.max()*100:+.0f} pire {w.min()*100:+.0f} semaines>0 {(w>0).mean()*100:.0f}%'
e=e.dropna(subset=['r1440'])
rc=[(t,x-.003) for t,x in zip(c.t,c.r15) if x==x]
for p,m in((.1,10),(.25,4)): print('Coree',p,sim(e,p,m));print('  + Coinbase',sim(e,p,m,rc))
print('choix Coree .25',sim(g[g.t<D1].dropna(subset=['r1440'])))
# filtre IA : appris sur le choix, juge sur l'examen
from sklearn.linear_model import LogisticRegression;from sklearn.preprocessing import StandardScaler;from sklearn.pipeline import make_pipeline
import lightgbm as lgb
V=['age','reac','vol','qv','flux','choc','p5','p60','p360','btc'];z=g.dropna(subset=['r1440']).copy();A=z[V].replace([np.inf,-np.inf],np.nan).fillna(0);y=(z.r1440<0).astype(int);d=z.t<D1-pd.Timedelta('2D');x=z.t>=D1
P=(make_pipeline(StandardScaler(),LogisticRegression(C=.1)).fit(A[d],y[d]).predict_proba(A[x])[:,1]+np.mean([lgb.LGBMClassifier(n_estimators=80,learning_rate=.03,num_leaves=5,min_child_samples=15,reg_lambda=5,random_state=s,subsample=.7,subsample_freq=1,verbose=-1).fit(A[d],y[d]).predict_proba(A[x])[:,1] for s in range(5)],0))/2
q=z[x].assign(p=P)
for top in(1,.5,.25): print('IA top',top,ligne(q[q.p>=q.p.quantile(1-top)]))
