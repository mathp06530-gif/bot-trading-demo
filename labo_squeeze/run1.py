import sys; sys.path.insert(0,".")
from bt import *
import pickle
Ds={s:prep(s) for s in SYMS}
pickle.dump(Ds,open("/home/user/data/Ds.pkl","wb"))
# funnel: share of bars meeting each condition
tot={}
for s,D in Ds.items():
    c=D["c"]; r4=c/sh(c,48)-1
    hh=pd.Series(D["h"]).rolling(6).max().values; ll=pd.Series(D["l"]).rolling(6).min().values
    doi=D["oi"]/sh(D["oi"],24)-1; p2=c/sh(c,24)-1
    with np.errstate(invalid="ignore"):
        A=(r4>=.04)&(r4<=.08); B=(hh-ll)/c<.006; C=(doi>=.08)&(doi<=.15)&(p2<.005); F=D["fr"]>.00045
    for name,x in [("n",np.ones_like(A)),("A",A),("B",B),("C",C),("F",F),("AB",A&B),("AC",A&C),("ABC",A&B&C),("ABCF",A&B&C&F),("ACF",A&C&F)]:
        tot[name]=tot.get(name,0)+int(x.sum())
print(tot)
