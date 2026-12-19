import sys; sys.path.insert(0,'/home/user/scripts')
from chasse import *
import pickle
res={}
for s in ["BTCUSDT","ETHUSDT","SOLUSDT"]:
    k,m=charge(s); lv=niveaux(k)
    sig=signaux(k,m,lv,oi_min=None,vol_mult=None)   # on garde tout, on filtre après
    res[s]=sig; print(s,len(lv),'niveaux',len(sig),'passages',flush=True)
pickle.dump(res,open('/home/user/labo/work/sig.pkl','wb'))
