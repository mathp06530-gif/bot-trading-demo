import sys; sys.path.insert(0,'/home/user/scripts')
from chasse import *
import pickle
r=pickle.load(open('/home/user/labo/work/sig.pkl','rb'))
rows=[]; rng=np.random.default_rng(1)
for s,v in r.items():
    k,_=charge(s); n=len(k)
    for x in v:
        if 'i' not in x: continue
        for tp2 in (0.009,0.010,0.012):
            g,iss=simule(k,x['i'],x['sd'],x['sl'],tp2=tp2)
            # contrôle hasard : même sens, même distance de stop, minute au hasard
            j=int(rng.integers(1000,n-2000)); e=k.o.values[j]
            slr=e*(1+x['sl_pct']) if x['sd']>0 else e*(1-x['sl_pct'])
            gh,_=simule(k,j,x['sd'],slr,tp2=tp2)
            rows.append({**{kk:x[kk] for kk in ('typ','sd','t','vr','doi','exc','sl_pct','raison')},'sym':s,'tp2':tp2,'net':g,'issue':iss,'hasard':gh})
    print(s,flush=True)
pd.DataFrame(rows).to_pickle('/home/user/labo/work/trades.pkl')
