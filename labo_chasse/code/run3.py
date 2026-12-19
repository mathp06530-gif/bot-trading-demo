import sys; sys.path.insert(0,'/home/user/scripts')
from chasse import *
import pickle
S=sys.argv[1].split(",")
def un(s):
    k,m=charge(s); lv=niveaux(k); sig=signaux(k,m,lv,oi_min=None,vol_mult=None)
    rows=[]
    for x in sig:
        if 'i' not in x: continue
        g,iss=simule(k,x['i'],x['sd'],x['sl'])
        rows.append({**{kk:x[kk] for kk in ('typ','sd','t','vr','doi','exc','sl_pct','raison')},'sym':s,'tp2':0.010,'net':g,'issue':iss,'hasard':np.nan})
    return rows
import concurrent.futures as cf
with cf.ProcessPoolExecutor(4) as ex: allr=[r for rr in ex.map(un,S) for r in rr]
pd.DataFrame(allr).to_pickle('/home/user/labo/work/trades_autres.pkl'); print('fini',len(allr))
