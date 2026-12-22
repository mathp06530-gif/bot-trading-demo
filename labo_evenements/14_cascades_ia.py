from commun import DEPOT, UNION
import pandas as pd,numpy as np,lightgbm as lgb
E=pd.read_pickle('casc.pkl').sort_values('t').reset_index(drop=True)
b=pd.read_pickle(UNION+'/1m/BTCUSDT.pkl').open.resample('5min').first();lb=np.log(b)
E['btc1h']=(lb-lb.shift(12)).reindex(E.t).values;E['btc15']=(lb-lb.shift(3)).reindex(E.t).values;E['btc24']=(lb-lb.shift(288)).reindex(E.t).values
g=E.groupby('t').z;E['nb']=g.transform('size');E['zm']=g.transform('mean')
a=E.t.astype('int64').values;u=E.t.dt.as_unit('ns').astype('int64').values;E['n1h']=np.arange(len(E))-np.searchsorted(u,u-3600*10**9)
V=['z','k','mv','p24','sd','btc1h','btc15','btc24','nb','zm','n1h']
for h in(60,240,1440):
    r=E[f'd1h{h}'];ok=r.notna();P=pd.Series(np.nan,E.index)
    for q in pd.date_range('2024-01-01','2026-10-01',freq='QS',tz='UTC'):
        tr=ok&(E.t<q-pd.Timedelta('2D'));te=ok&(E.t>=q)&(E.t<q+pd.DateOffset(months=3))
        w=1/np.sqrt(E[tr].groupby(E.t.dt.floor('h')).t.transform('size'))
        P[te]=np.mean([lgb.LGBMClassifier(n_estimators=200,learning_rate=.03,num_leaves=8,min_child_samples=100,subsample=.7,subsample_freq=1,colsample_bytree=.7,reg_lambda=10,random_state=s,verbose=-1).fit(E.loc[tr,V],r[tr]>0,sample_weight=w).predict_proba(E.loc[te,V])[:,1] for s in range(3)],0)
    d=E[P.notna()].assign(p=P,r=r);
    for top in(1,.25,.1,.03):
        x=d[(d.p-.5).abs()>=(d.p-.5).abs().quantile(1-top)];s=np.sign(x.p-.5)*x.r;c=-np.sign(x.z)*x.r
        j=lambda y:(y.groupby(x.t.dt.floor('D')).mean()-.002)
        f=lambda y:f'{(y>0).mean()*100:.0f}% net {j(y).mean()*100:+.2f}/jour t{j(y).mean()/j(y).std()*len(j(y))**.5:+.1f}'
        print(h,top,len(x),x.t.dt.floor('D').nunique(),'j | IA',f(s),'| sans IA (contre le choc)',f(c))
