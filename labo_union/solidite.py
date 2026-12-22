"""Le bot fusionné est-il solide ? On change tout ce qu'on peut changer et on regarde si le gain reste."""
import json
import os
import sys

import numpy as np
import pandas as pd

from . import specialistes as sp
from .equipe import DEV, EXA, Marche, fusion, mesures, notes
from .predire import ICI


def essai(quoi):
    P = sp.panneau()
    N = {k: s.reindex(columns=P["close"].columns) for k, s in notes()[0].items()}
    M = Marche(P)
    dev, exa = (M.idx >= DEV[0]) & (M.idx < DEV[1]), (M.idx >= EXA[0]) & (M.idx < EXA[1])
    out = {}

    def noter(nom, W, cout=1.0, retard=0):
        W = np.roll(W, retard, axis=0)
        g = M.pnl(W) - (cout - 1) * M.cout(W)
        c = 0.2 / (g[dev].resample("1D").sum().std() * np.sqrt(365))
        o = {"dev": mesures(g[dev], c)["sharpe"], **mesures(g[exa], c)}
        out[nom] = o
        print(f"{nom:38} dev {o['dev']:5} exa {o['sharpe']:5} {o['par_an_pct']}%/an baisse {o['pire_baisse_pct']}% {o['annees']}", flush=True)
        return g * c

    if quoi == "base":
        S = fusion(N, P, P["univers"])
        W = M.positions(S)
        g = noter("base (3 jours)", W)
        noter("ordre retardé de 4 h de plus", W, retard=1)
        noter("ordre retardé de 1 jour de plus", W, retard=6)
        noter("frais doublés", W, cout=2)
        noter("achats seulement", M.positions(S.clip(lower=0)))
        noter("ventes seulement", M.positions(S.clip(upper=0)))
        noter("tampon 0,1", M.positions(S, .1))
        noter("tampon 0,5", M.positions(S, .5))
        noter("BTC + ETH seulement", M.positions(S * S.columns.isin(["BTCUSDT", "ETHUSDT"])))
        j = g[exa].resample("1D").sum()
        m = j.resample("ME").sum().to_numpy()
        r = np.random.default_rng(0)
        b = [(lambda x: x.mean() / x.std() * np.sqrt(12))(m[r.integers(0, len(m), len(m))]) for _ in range(5000)]
        btc = pd.Series(M.R[:, list(P["close"].columns).index("BTCUSDT")], M.idx)[exa].resample("1D").sum()
        out["incertitude"] = {"sharpe_95": [round(float(x), 2) for x in np.quantile(b, [.025, .975])], "lien_btc": round(float(j.corr(btc)), 2),
                              "expo_nette_moy": round(float((W[exa].sum(1) / np.abs(W[exa]).sum(1).mean()).mean()), 2)}
        print(out["incertitude"])
        s = np.sign(W[exa])  # taux de réussite des positions : une position = une crypto tenue dans le même sens
        ra, wi = M.R[exa], []
        for k in range(s.shape[1]):
            x = s[:, k]
            bl = np.flatnonzero(np.diff(np.concatenate([[0], x])) != 0)
            for a, z in zip(bl, np.append(bl[1:], len(x))):
                if x[a] and a + 1 < len(x):
                    wi.append(x[a] * (np.prod(1 + ra[a + 1:z + 1, k]) - 1) - .001)
        wi = np.array(wi)
        out["trades"] = {"n": len(wi), "reussite": round(100 * float((wi > 0).mean()), 1), "gain_moy": round(100 * float(wi[wi > 0].mean()), 2), "perte_moy": round(100 * float(wi[wi <= 0].mean()), 2)}
        print(out["trades"])
    elif quoi == "variantes":
        for h in (1, 5, 10):
            noter(f"horizon {h} jours", M.positions(fusion(N, P, P["univers"], h)))
        noter("sans les notes des bots", M.positions(fusion({}, P, P["univers"])))
    elif quoi == "graines":
        for g in (1, 2, 3):
            noter(f"autre tirage {g}", M.positions(fusion(N, P, P["univers"], 3, g)))
    else:
        for g in range(1, 6):
            noter(f"TÉMOIN réponses mélangées {g}", M.positions(fusion(N, P, P["univers"], 3, g, True)))
    json.dump(out, open(os.path.join(ICI, "resultats", f"solidite-{quoi}.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    essai(sys.argv[1])
