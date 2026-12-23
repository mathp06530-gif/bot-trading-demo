from commun import ANCIEN, ICI, UNION
import pandas as pd,numpy as np,json
X=pd.concat([pd.read_pickle('X.pkl'),pd.read_pickle(ANCIEN+'/X.pkl').query("type=='ouverture_coinbase' or type=='ouverture_upbit'")]);F=.003
D1=pd.Timestamp('2025-01-01',tz='UTC');D2=pd.Timestamp('2026-08-01',tz='UTC')
def st(r):
    if len(r)<2: return f'n{len(r)}'
    rng=np.random.default_rng(0);b=rng.choice(r.values,(4000,len(r))).mean(1)
    s=np.sort(r.values); return f'n{len(r):3d} gagn {(r>0).mean()*100:3.0f}% net {r.mean()*100:+6.2f} [{np.quantile(b,.025)*100:+.2f};{np.quantile(b,.975)*100:+.2f}] med {r.median()*100:+.2f} sans5 {s[:-5].mean()*100 if len(s)>5 else np.nan:+.2f} pire {r.min()*100:.0f}'
def R(g,h,s,sl,f=F):
    g=g.dropna(subset=[f'r{h}']); r=s*g[f'r{h}']
    if sl: r=pd.Series(np.where((g[f'hi{h}'] if s<0 else -g[f'lo{h}'])>=sl,-sl-.01,r),index=g.index)
    return (r-f).groupby(g.t).mean(),(s*g[f'r{h}']>0).groupby(g.t).mean().mean()
if __name__=='__main__':
    for ty,dl,h,s,sl in json.load(open(ICI+'/regles.json'))['regles']:
        g=X[(X.type==ty)&(X.delai==dl)];cut=D2 if ty[:4]=='anno' or ty in('retrait_upbit','retrait_bithumb') else D1
        print(f'== {ty} +{dl} tenue {h} sens {s:+d} stop {sl}')
        for n,m in(('choix ',g.t<cut),('EXAMEN',g.t>=cut)):
            if m.any(): r,j=R(g[m],h,s,sl);print('  ',n,f'sens juste {j*100:3.0f}%',st(r))
        r,_=R(g[g.t>=cut],h,s,sl)
        if cut==D1: print('      par an',{y:(len(z),round(z.mean()*100,2)) for y,z in r.groupby(r.index.year)})
