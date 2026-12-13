# Test des signaux footprint de Kara sur barres range (10 cases), aggTrades BTCUSDT perpétuel Binance.
import sys, glob, numpy as np, pandas as pd, numba as nb
R=10
@nb.njit(cache=True)
def trade(O,H,L,C,T,k,sens,e,stop,tgt,maxms):
    # entrée à e (cases) après la barre k ; on suit les barres suivantes ; stop d'abord si les deux le même barre
    for i in range(k+1,len(O)):
        if T[i]-T[k]>maxms: return (C[i-1]-e)*sens,0
        if sens==1:
            if L[i]<=stop: return stop-e,-1
            if H[i]>=tgt: return tgt-e,1
        else:
            if H[i]>=stop: return e-stop,-1
            if L[i]<=tgt: return e-tgt,1
    return (C[-1]-e)*sens,0
@nb.njit(cache=True)
def scan(O,H,L,C,T,A,B,vmin,kind,p1,p2,maxms):
    # renvoie: index barre signal, sens, pnl cases, risque cases, issue
    out=np.zeros((len(O),5))
    m=0; busy=0
    for k in range(5,len(O)-1):
        if T[k]<busy: continue
        v=vmin[k]
        if not v>0: continue
        sens=0; e=0; stop=0; tgt=0; kk=k
        if kind==1:   # imbalances empilées -> zone, entrée au 1er retour dans la zone
            for side in (1,-1):
                run=0; best=-1; lo=0; hi=0
                for p in range(L[k],H[k]+1):
                    j=p-O[k]+R
                    if side==1:
                        ok= j>=1 and A[k,j]>=v and A[k,j]>=3*B[k,j-1]
                    else:
                        ok= j<=2*R-1 and B[k,j]>=v and B[k,j]>=3*A[k,j+1]
                    if ok:
                        run+=1
                        if run>=3 and best<0: best=1; lo=p-run+1
                        if best>0 and run>=3: hi=p
                    else:
                        run=0
                if best>0:
                    # attendre le retour dans la zone (max p2 barres)
                    for i in range(k+1,min(k+1+p2,len(O)-1)):
                        if side==1 and L[i]<=hi:
                            sens=1; e=hi; stop=lo-1; tgt=e+p1*(e-stop); kk=i-1; break
                        if side==-1 and H[i]>=lo:
                            sens=-1; e=lo; stop=hi+1; tgt=e-p1*(stop-e); kk=i-1; break
                    if sens!=0: break
        elif kind==2: # poor high/low : vers l'extrême inachevé, extrême opposé net
            jh=H[k]-O[k]+R; jl=L[k]-O[k]+R
            poorH=A[k,jh]>0 and B[k,jh]>0; cleanH=A[k,jh]==0
            poorL=A[k,jl]>0 and B[k,jl]>0; cleanL=B[k,jl]==0
            if poorH and cleanL and C[k]<H[k]: sens=1; e=C[k]; tgt=H[k]; stop=e-p1*(tgt-e)
            elif poorL and cleanH and C[k]>L[k]: sens=-1; e=C[k]; tgt=L[k]; stop=e+p1*(e-tgt)
        elif kind==3: # gap : case vide dans la barre, on va la rechercher
            for p in range(L[k]+1,H[k]):
                j=p-O[k]+R
                if A[k,j]==0 and B[k,j]==0 and p!=C[k]:
                    sens=1 if p>C[k] else -1; e=C[k]; tgt=p; stop=e-sens*p1*abs(p-e); break
        elif kind==4 or kind==5: # 4 absorption au plus bas -> achat ; 5 acheteurs piégés au plus haut -> vente
            if kind==4:
                jl=L[k]-O[k]+R
                if B[k,jl]>=p1*v:
                    ok=True
                    for i in range(k+1,k+1+p2):
                        if i>=len(O)-1 or L[i]<L[k]: ok=False; break
                    if ok: kk=k+p2; sens=1; e=C[kk]; stop=L[k]-1; tgt=e+2*(e-stop)
            else:
                jh=H[k]-O[k]+R
                if A[k,jh]>=p1*v:
                    ok=True
                    for i in range(k+1,k+1+p2):
                        if i>=len(O)-1 or H[i]>H[k]: ok=False; break
                    if ok: kk=k+p2; sens=-1; e=C[kk]; stop=H[k]+1; tgt=e-2*(stop-e)
        if sens==0 or kk>=len(O)-1: continue
        risk=abs(e-stop)
        if risk<=0: continue
        pnl,iss=trade(O,H,L,C,T,kk,sens,e,stop,tgt,maxms)
        out[m,0]=kk; out[m,1]=sens; out[m,2]=pnl; out[m,3]=risk; out[m,4]=iss; m+=1
        busy=T[kk]  # 1 signal à la fois (pas de doublons sur la même barre)
    return out[:m]
def charge(f,melange,seed):
    z=np.load(f); O,H,L,C,T,A,B=[z[x] for x in 'OHLCTAB']
    if melange:
        rng=np.random.default_rng(seed); idx=rng.permutation(len(O))
        dO=O[idx]; H2=H[idx]-dO; L2=L[idx]-dO; C2=C[idx]-dO; A,B=A[idx],B[idx]
        start=np.concatenate([[O[0]],O[0]+np.cumsum(C2)[:-1]])
        O,H,L,C=start,start+H2,start+L2,start+C2
    cellv=(A.sum(1)+B.sum(1))/np.maximum((A>0).sum(1)+(B>0).sum(1),1)
    vmin=pd.Series(cellv).rolling(500,min_periods=100).median().shift(1).values  # volume mini automatique (passé seulement)
    return O,H,L,C,T,A.astype(np.float64),B.astype(np.float64),vmin
TESTS={1:('Zone d\'imbalances empilées (retour dans la zone)',[(r,w) for r in (1,2,3) for w in (20,100)]),
       2:('Poor high/low (aller chercher l\'extrême inachevé)',[(r,0) for r in (0.5,1,2)]),
       3:('Gap (aller rechercher la case vide)',[(r,0) for r in (0.5,1,2)]),
       4:('Absorption au plus bas -> achat',[(x,c) for x in (3,5,10) for c in (1,3,5)]),
       5:('Acheteurs piégés au plus haut -> vente',[(x,c) for x in (3,5,10) for c in (1,3,5)])}
if __name__=='__main__':
    MODE=sys.argv[1]; rows=[]
    for f in sorted(glob.glob('/home/user/kara/BTCUSDT-aggTrades-*.npz')):
        mois=f.split('aggTrades-')[1][:7]
        O,H,L,C,T,A,B,vmin=charge(f,MODE=='melange',int(mois.replace('-','')))
        for kind,(nom,grid) in TESTS.items():
            for p1,p2 in grid:
                r=scan(O,H,L,C,T,A,B,vmin,kind,p1,p2,4*3600*1000)
                for x in r: rows.append((mois,kind,p1,p2,x[1],x[2],x[3],x[4]))
        print(mois,len(rows),flush=True)
    pd.DataFrame(rows,columns=['mois','test','p1','p2','sens','pnl','risque','issue']).to_pickle(f'/home/user/kara/trades_{MODE}.pkl')
