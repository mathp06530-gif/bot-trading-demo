import sys; sys.path.insert(0,".")
from bt import *; import pickle
Ds=pickle.load(open("/home/user/data/Ds.pkl","rb"))
def ev(name,fn,H=(12,48,96)):
    res={h:[] for h in H}; yrs={h:[] for h in H}
    for D in Ds.values():
        c=D["c"]; m=fn(D); idx=np.flatnonzero(m); last=-10**9
        for i in idx:
            if i-last<96 or i+max(H)>=len(c): continue
            last=i
            for h in H: res[h].append(-(c[i+h]/c[i]-1)-0.001); yrs[h].append(D["year"][i])
    s=f"{name:48s} n={len(res[H[0]]):5d}"
    for h in H:
        a=np.array(res[h]); y=np.array(yrs[h])
        s+=f" | short {h*5//60}h {a.mean()*100:+.2f}% (22-23 {a[y<=2023].mean()*100:+.2f} / 24-26 {a[y>=2024].mean()*100:+.2f})"
    print(s)
def r4(D): c=D["c"]; return c/sh(c,48)-1
def doi(D): return D["oi"]/sh(D["oi"],24)-1
with np.errstate(invalid="ignore",divide="ignore"):
    ev("TEMOIN short au hasard (1 barre/500)",lambda D: np.random.default_rng(1).random(len(D["c"]))<.002)
    ev("funding > 0,045 %",lambda D: D["fr"]>.00045)
    ev("hausse 4h +4..8 %",lambda D:(r4(D)>=.04)&(r4(D)<=.08))
    ev("hausse 4h +4..8 % & funding > 0,045 %",lambda D:(r4(D)>=.04)&(r4(D)<=.08)&(D["fr"]>.00045))
    ev("hausse 4h >= 4 % & funding > 0,02 %",lambda D:(r4(D)>=.04)&(D["fr"]>.0002))
    ev("OI 2h +8..15 %",lambda D:(doi(D)>=.08)&(doi(D)<=.15))
    ev("OI 2h >= +5 % & prix 2h < 0,5 %",lambda D:(doi(D)>=.05)&(D["c"]/sh(D["c"],24)-1<.005))
    ev("hausse 4h >= 4 % & OI 2h >= +3 %",lambda D:(r4(D)>=.04)&(doi(D)>=.03))
    ev("hausse 4h >= 8 % & funding > 0,02 %",lambda D:(r4(D)>=.08)&(D["fr"]>.0002))
