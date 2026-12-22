"""VERDICT, UNE SEULE FOIS : versions figées avant, jugées sur les cryptos classées 21 à 50, jamais regardées (2024 -> 11/2026).

A. vote 4 h sur le sens (appris sur les 5 grandes cryptos, seuils de 2023, aucune information sur le nom de la crypto) ;
B. bot unique (4 bots à règles + infos de marché, appris sur le top 20) ;
C. élan 2 semaines : acheter les 20 % plus fortes, vendre les 20 % plus faibles, refait chaque lundi.
"""
import json
import os
import pickle

import numpy as np
import pandas as pd

from . import specialistes as sp
from .donnees import CACHE, GRANDES, bougies
from .equipe import DEV, EXA, Marche, fusion, mesures
from .predire import FRAIS, ICI, ias, indices

RANGS = (20, 50)


def regles(P):
    J, idx = sp.jour(P), P["close"].index
    return {"tendance": sp.vers_4h(sp.carver(J), idx), "cassures": sp.vers_4h(sp.donchian(J), idx),
            "tortue": sp.vers_4h(sp.tortue(J)[0], idx), "ema": sp.ema4h(P)}


def ic(x, jours, f=np.mean):
    g = np.random.default_rng(0)
    d = pd.DataFrame({"x": np.asarray(x, float), "j": jours}).groupby("j").x.agg(["sum", "count"]).to_numpy()
    b = [(lambda k: d[k, 0].sum() / d[k, 1].sum())(g.integers(0, len(d), len(d))) for _ in range(2000)]
    return [round(100 * float(v), 3) for v in np.quantile(b, [.025, .975])]


def test_a(P):
    cles = ("open", "high", "low", "close", "volume", "achats", "nb")
    D = {s: bougies(s, "4h") for s in GRANDES}
    fb = indices(D["BTCUSDT"])

    def table(d):
        f = indices(d, fb).astype("float32")
        f["ret"] = d.close.shift(-1) / d.close - 1
        return f.dropna()
    T = pd.concat([table(d) for d in D.values()])
    U, V = P["univers"], []
    for s in U.columns:
        f = table(pd.DataFrame({k: P[k][s] for k in cles}).dropna())
        f["fin"] = P["fin"][s].shift(-1).reindex(f.index).fillna(0)
        V.append(f[U[s].reindex(f.index)])
    V = pd.concat(V)
    cols = [c for c in T if c != "ret"]
    P5, PR = [], []
    for a in (2023, 2024, 2025, 2026):
        app = T[(T.index + pd.Timedelta(hours=8) < pd.Timestamp(f"{a}-01-01", tz="UTC")) & (T.index.year >= a - 4)]
        M = ias(len(app))
        for (src, dest) in ((T, P5), (V, PR)):
            te = src[src.index.year == a]
            if a == 2023 and src is V:
                continue
            dest.append(te[["ret"] + (["fin"] if "fin" in te else [])].assign(an=a))
            for n, m in M.items():
                if src is T:
                    m.fit(app[cols], app.ret > 0)
                dest[-1][n] = m.predict_proba(te[cols])[:, 1]
    P5, PR = pd.concat(P5), pd.concat(PR)
    sd = {n: P5.loc[P5.an == 2023, n].std() for n in ias(1000)}
    for R in (P5, PR):
        R["v"] = sum((R[n] - .5) / sd[n] for n in sd)
    dev = P5[P5.an == 2023].v.abs()
    out = []
    for nom, R in (("5 grandes, 2024-26 (déjà vu)", P5[P5.an >= 2024]), ("RÉSERVE rangs 21-50", PR)):
        for p in (1, .1, .05, .02, .01):
            k = R[R.v.abs() > (dev.quantile(1 - p) if p < 1 else -1)]
            s = np.sign(k.v)
            g = s * k.ret - FRAIS - (s * k.fin if "fin" in k else 0)
            j = k.index.date
            base = max((k.ret > 0).mean(), (k.ret < 0).mean())
            out.append({"ou": nom, "part": p, "n": len(k), "instants": int(k.index.nunique()), "jours": len(set(j)), "reussite": round(100 * float((s * k.ret > 0).mean()), 1),
                        "reussite_ic": ic(s * k.ret > 0, j), "meme_moment_sans_ia": round(100 * float(base), 1), "achats_pct": round(100 * float((s > 0).mean())),
                        "net_pct": round(100 * float(g.mean()), 3), "net_ic": ic(g, j), "par_an": {int(a): round(100 * float((s * k.ret > 0)[k.an == a].mean()), 1) for a in sorted(k.an.unique())}})
            print(out[-1], flush=True)
    return out


def juger(nom, M, S, k=None, tampon=.25):
    W = M.positions(S, tampon)
    g = M.pnl(W)
    exa = (M.idx >= EXA[0]) & (M.idx < EXA[1])
    dev = (M.idx >= DEV[0]) & (M.idx < DEV[1])
    k = .2 / (g[dev].resample("1D").sum().std() * np.sqrt(365))
    o = mesures(g[exa], k)
    m = g[exa].resample("ME").sum().to_numpy()
    r = np.random.default_rng(0)
    o["sharpe_ic"] = [round(float(x), 2) for x in np.quantile([(lambda x: x.mean() / x.std() * np.sqrt(12))(m[r.integers(0, len(m), len(m))]) for _ in range(3000)], [.025, .975])]
    print(nom, o, flush=True)
    return o, g * k


def elan2s(P):
    c, U = P["close"], P["univers"]
    r = c.pct_change(84, fill_method=None).where(U).rank(axis=1, pct=True)
    S = (r > .8).astype(float) - (r <= .2).astype(float)
    lundi = (c.index.dayofweek == 6) & (c.index.hour == 20)
    S[~lundi] = np.nan
    return S.ffill(limit=41).fillna(0)


if __name__ == "__main__":
    P, Q = sp.panneau(), sp.panneau(RANGS)
    # BTC sert seulement d'information de marché (jamais tradé dans la réserve)
    if "BTCUSDT" not in Q["close"]:
        for k in Q:
            Q[k]["BTCUSDT"] = False if k == "univers" else P[k]["BTCUSDT"]
    NP, NQ = regles(P), regles(Q)
    MP, MQ = Marche(P), Marche(Q)
    out, series = {}, {}
    out["B top 20 (déjà vu)"], series["B top 20"] = juger("B top 20 (déjà vu)", MP, fusion(NP, P, P["univers"]))
    out["C top 20 (déjà vu)"], series["C top 20"] = juger("C top 20 (déjà vu)", MP, elan2s(P))
    out["B RÉSERVE"], series["B réserve"] = juger("B RÉSERVE", MQ, fusion(NP, P, P["univers"], ailleurs=(NQ, Q, Q["univers"])))
    out["C RÉSERVE"], series["C réserve"] = juger("C RÉSERVE", MQ, elan2s(Q))
    out["A"] = test_a(Q)
    json.dump(out, open(os.path.join(ICI, "resultats", "reserve.json"), "w"), ensure_ascii=False, indent=1)
    pickle.dump(series, open(os.path.join(CACHE, "series.pkl"), "wb"))
