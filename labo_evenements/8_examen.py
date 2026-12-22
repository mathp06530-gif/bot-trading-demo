from commun import DEPOT, UNION
import pandas as pd,numpy as np,json
X=pd.read_pickle('X.pkl');C=pd.read_pickle('C.pkl');F=.003;rng=np.random.default_rng(0)
d0=pd.Timestamp('2025-01-01',tz='UTC')
def st(r):
    b=rng.choice(r.values,(4000,len(r)));w=(b>F).mean(1)
    return f'n{len(r):3d} sens juste {(r>0).mean()*100:3.0f}% gagnants {(r>F).mean()*100:3.0f}% [{np.quantile(w,.025)*100:.0f};{np.quantile(w,.975)*100:.0f}] net {(r.mean()-F)*100:+5.2f}% [{(np.quantile(b.mean(1),.025)-F)*100:+.2f};{(np.quantile(b.mean(1),.975)-F)*100:+.2f}] med {(r.median()-F)*100:+.2f} pire {(r.min()-F)*100:.1f}'
for ty,dl,h,s in json.load(open(DEPOT+'/labo_evenements/regles.json'))['regles']:
    print(f'== {ty} +{dl}min tenue {h}min sens {s}')
    q=lambda Z,m:(s*Z[m&(Z.type==ty)&(Z.delai==dl)].groupby('t')[f'r{h}'].mean()).dropna()
    e=q(X,X.t>=d0); print('  choix ',st(q(X,X.t<d0))); print('  EXAMEN',st(e))
    for y in(2025,2026): 
        z=e[e.index.year==y]; print('    ',y,len(z),f'{(z>F).mean()*100:.0f}% {(z.mean()-F)*100:+.2f}')
    g=X[(X.t>=d0)&(X.type==ty)&(X.delai==dl)]; k=(s*(g[f'r{h}']-g[f'b{h}'])).groupby(g.t).mean().dropna(); print('  vs BTC',st(k))
    print('  veille',st(q(C,C.t>=d0)))
    a=g[f'hi{h}'] if s<0 else -g[f'lo{h}']; print('  pire recul en cours: median %.1f%% 90e %.1f%% max %.1f%%'%tuple(a.quantile([.5,.9,1])*100))
