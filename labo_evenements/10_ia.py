from commun import DEPOT, UNION
import pandas as pd,numpy as np,lightgbm as lgb,warnings,sys;warnings.filterwarnings('ignore')
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
X=pd.read_pickle('X.pkl');F=.003
NUM=['age','reac','vol','qv','flux','choc','p5','p60','p360','btc']
def run(dl,h,seed=0,shuf=False):
    g=X[(X.delai==dl)&X[f'r{h}'].notna()].sort_values('t').reset_index(drop=True)
    A=pd.concat([g[NUM].replace([np.inf,-np.inf],np.nan).fillna(0),pd.get_dummies(g.type).astype(float)],axis=1).astype(float)
    A['age']=np.log1p(A.age); y=(g[f'r{h}']>0).astype(int).values
    if shuf: y=np.random.default_rng(seed).permutation(y)
    P=np.full(len(g),np.nan);R=np.full(len(g),np.nan)
    for q in pd.date_range('2025-01-01','2026-10-01',freq='QS',tz='UTC'):
        te=(g.t>=q)&(g.t<q+pd.offsets.QuarterBegin(1,startingMonth=1)); tr=g.t<q-pd.Timedelta('2D')
        if not te.any(): continue
        w=1/g[tr].groupby('t').t.transform('size').values
        a=make_pipeline(StandardScaler(),LogisticRegression(C=.1)).fit(A[tr],y[tr],logisticregression__sample_weight=w).predict_proba(A[te])[:,1]
        b=np.mean([lgb.LGBMClassifier(n_estimators=120,learning_rate=.03,num_leaves=6,min_child_samples=15,subsample=.7,subsample_freq=1,colsample_bytree=.6,reg_lambda=5,random_state=seed+k,verbose=-1,n_jobs=3).fit(A[tr],y[tr],sample_weight=w).predict_proba(A[te])[:,1] for k in range(5)],0)
        P[te]=(a+b)/2
        m=pd.Series(y[tr]).groupby(g.type[tr].values).mean(); R[te]=g.type[te].map(m).fillna(.5)
    k=~np.isnan(P); return g[k].assign(p=P[k],regle=R[k],y=y[k],r=g[f'r{h}'][k])
def bilan(d,p,top):
    c=(d[p]-.5).abs(); d=d[c>=c.quantile(1-top)]; s=np.sign(d[p]-.5); n=s*d.r-F; ok=((d[p]>.5)==(d.y==1))
    rng=np.random.default_rng(0); gr=[x.values for _,x in n.groupby(d.t)]; bs=[np.concatenate([gr[i] for i in rng.integers(0,len(gr),len(gr))]).mean() for _ in range(1000)]
    return f'n{len(d):3d}/{d.t.nunique():3d} sens {ok.mean()*100:3.0f}% net {n.mean()*100:+5.2f} [{np.quantile(bs,.025)*100:+.1f};{np.quantile(bs,.975)*100:+.1f}]'
for dl,h in((1,15),(5,60),(5,240),(5,1440)):
    d=run(dl,h)
    for top in(1,.5,.25,.1): print(f'+{dl} {h}min top {top}: IA {bilan(d,"p",top)} || regle {bilan(d,"regle",top)}')
    print('    par type (sens IA / regle):',{t:(len(g),round(((g.p>.5)==(g.y==1)).mean()*100),round(((g.regle>.5)==(g.y==1)).mean()*100)) for t,g in d.groupby('type')})
    z=[run(dl,h,s,True) for s in range(4)]; 
    f=lambda q:np.mean([(((x.p>.5)==(x.y==1))[(x.p-.5).abs()>=(x.p-.5).abs().quantile(1-q)]).mean() for x in z])*100
    print(f'    melange: tout {f(1):.0f}% top25 {f(.25):.0f}%')
