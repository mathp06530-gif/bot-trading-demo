# aggTrades -> barres range (10 cases) avec footprint bid x ask par case. Réglage Kara : 50 $ / cases 5 $ à ~80 k$ ;
# ici la case = 0,00625 % du prix du début du mois (= 5 $ à 80 k$), pour comparer les années.
import sys, zipfile, numpy as np, pandas as pd, numba as nb
@nb.njit(cache=True)
def build(c, q, sell, t, R):
    n=len(c); maxb=n//2+10
    T=np.empty(maxb,np.int64); O=np.empty(maxb,np.int64); H=np.empty(maxb,np.int64); L=np.empty(maxb,np.int64); C=np.empty(maxb,np.int64)
    A=np.zeros((maxb,2*R+1),np.float32); B=np.zeros((maxb,2*R+1),np.float32)
    k=0; o=c[0]; h=o; l=o
    for i in range(n):
        x=c[i]
        nh=max(h,x); nl=min(l,x)
        if nh-nl>R:
            T[k]=t[i-1]; O[k]=o; H[k]=h; L[k]=l; C[k]=c[i-1]; k+=1
            o=x; h=x; l=x
        else:
            h=nh; l=nl
        j=x-o+R
        if sell[i]: B[k,j]+=q[i]
        else: A[k,j]+=q[i]
    return T[:k],O[:k],H[:k],L[:k],C[:k],A[:k],B[:k]
f=sys.argv[1]; z=zipfile.ZipFile(f); name=z.namelist()[0]
hdr=z.open(name).readline().decode().startswith('agg')
d=pd.read_csv(z.open(name),header=0 if hdr else None,usecols=[1,2,5,6])
d.columns=['price','quantity','transact_time','is_buyer_maker']
d['is_buyer_maker']=d.is_buyer_maker.astype(str).str.lower().eq('true')
cell=d.price.iloc[0]*0.0000625
c=np.floor(d.price.values/cell).astype(np.int64)
T,O,H,L,C,A,B=build(c,d.quantity.values,d.is_buyer_maker.values,d.transact_time.values,10)
np.savez_compressed(sys.argv[2],T=T,O=O,H=H,L=L,C=C,A=A,B=B,cell=cell,p0=d.price.iloc[0])
print(f, len(d), 'trades ->', len(T), 'barres, case', round(cell,3))
