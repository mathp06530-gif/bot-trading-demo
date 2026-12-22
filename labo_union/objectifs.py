"""Peut-on afficher 80-90 % de réussite ? Oui, avec un petit objectif et un grand stop. Mais gagne-t-on ?

On suit le sens donné par le vote des IA en 4 h, puis on sort à l'objectif ou au stop (chemin réel en 15 min,
stop compté en premier si les deux sont touchés, sortie forcée après 7 jours). Témoin : sens tiré au hasard.
"""
import json
import os

import numpy as np
import pandas as pd

from .donnees import GRANDES, bougies, regrouper
from .predire import FRAIS, ICI

PAS = 7 * 96


def chemin(h, l, c, i, s, tp, sl):
    e = c[i]
    H, L = h[i + 1:i + 1 + PAS], l[i + 1:i + 1 + PAS]
    but, stop = e * (1 + s * tp), e * (1 - s * sl)
    a = np.flatnonzero(H >= but if s > 0 else L <= but)
    b = np.flatnonzero(L <= stop if s > 0 else H >= stop)
    a, b = (a[0] if len(a) else PAS), (b[0] if len(b) else PAS)
    if b <= a and b < PAS:
        return -sl
    if a < PAS:
        return tp
    return s * (c[min(i + PAS, len(c) - 1)] / e - 1)


def main():
    R = pd.read_pickle(os.path.join(os.environ["LABO_UNION_CACHE"], "pred", "4h.pkl"))
    dev = R[R.an == 2023]
    E = R[R.an >= 2024]
    g = np.random.default_rng(0)
    lignes = []
    M = {}
    for i, s in enumerate(GRANDES):
        q = regrouper(bougies(s, "1m", "2021-01"), "15min")
        e4 = regrouper(q, "4h")
        atr = ((e4.high - e4.low) / e4.close).rolling(42).mean()
        M[i] = (q, atr)
    for part in (1, .1, .02):
        seuil = (dev.Vote - .5).abs().quantile(1 - part) if part < 1 else -1
        K = E[(E.Vote - .5).abs() > seuil]
        for tp, sl in ((.25, 1), (.5, 2), (.5, 4), (1, 4), (1, 1), (2, 1)):
            r, rh = [], []
            for i in M:
                q, atr = M[i]
                h, l, c = (q[k].to_numpy() for k in ("high", "low", "close"))
                k = K[K.crypto == i]
                pos = q.index.get_indexer(k.index + pd.Timedelta(minutes=225))  # dernière bougie 15 min du 4 h
                a = atr.reindex(k.index).to_numpy()
                for j, s, w in zip(pos, np.where(k.Vote > .5, 1, -1), a):
                    if j > 0 and w > 0:
                        r.append(chemin(h, l, c, j, s, tp * w, sl * w))
                        rh.append(chemin(h, l, c, j, g.choice((-1, 1)), tp * w, sl * w))
            r, rh = np.array(r), np.array(rh)
            lignes.append({"part": part, "objectif_atr": tp, "stop_atr": sl, "n": len(r),
                           "reussite": round(100 * (r > 0).mean(), 1), "net_pct": round(100 * (r.mean() - FRAIS), 3),
                           "hasard_reussite": round(100 * (rh > 0).mean(), 1), "hasard_net_pct": round(100 * (rh.mean() - FRAIS), 3)})
            print(lignes[-1], flush=True)
    json.dump(lignes, open(os.path.join(ICI, "resultats", "objectifs.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
