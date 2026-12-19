from sim import *
def trades(sig=(30,15), stop=0.02, fee=0.0005, fund=0.0003, symset=None, pyr=0, step=0.04):
    if sig not in SIG: SIG[sig]=prep(*sig)
    ls, ss, lx, sx = SIG[sig]; out=[]
    for s in range(len(syms)):
        if symset and syms[s] not in symset: continue
        t=0; n=len(idx)-1
        while t < n:
            d = 1 if ls[t,s] else (-1 if ss[t,s] else 0)
            if not d: t+=1; continue
            e=O[t+1,s]; st=e*(1-d*stop); j=t+1; r=None
            while j < n:
                if (d>0 and L[j,s]<=st) or (d<0 and H[j,s]>=st):
                    px=min(O[j,s],st) if d>0 else max(O[j,s],st); r=d*(px/e-1); break
                if (d>0 and lx[j,s]) or (d<0 and sx[j,s]):
                    px=O[j+1,s]; r=d*(px/e-1); j+=1; break
                j+=1
            if r is None or np.isnan(r): break
            out.append((idx[t+1], idx[j], syms[s], d, r-2*fee-fund*(j-t-1)))
            t=j
    return pd.DataFrame(out, columns=["entree","sortie","sym","sens","r"])
if __name__=="__main__":
    M11="BTC ETH SOL BNB XRP ADA DOGE LTC LINK TRX".split()
    for name, ss_ in (("10 cryptos",M11),("52 cryptos",None)):
        T=trades(symset=ss_)
        for a,b in ((2021,2022),(2023,2026)):
            x=T[(T.entree.dt.year>=a)&(T.entree.dt.year<=b)]
            print(name,a,b,len(x),"moy %.2f%%"%(100*x.r.mean()),"gagn %.0f%%"%(100*(x.r>0).mean()), "long %.2f short %.2f"%(100*x[x.sens>0].r.mean(),100*x[x.sens<0].r.mean()))
