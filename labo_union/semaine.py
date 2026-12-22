"""+625 % en une semaine : quel risque faut-il, quelle chance d'y arriver, quelle chance de tout perdre ?
On rejoue chaque semaine de 2024-2026 en multipliant la taille de la meilleure équipe (bot unique + élan 2 semaines)."""
import json
import os
import pickle

import numpy as np
import pandas as pd

from .donnees import CACHE
from .equipe import EXA
from .predire import ICI

S = pickle.load(open(os.path.join(CACHE, "series.pkl"), "rb"))
exa = lambda r: r[(r.index >= EXA[0]) & (r.index < EXA[1])]
out = {}
for nom, r in {"bot unique, top 20": S["B top 20"], "bot unique, réserve": S["B réserve"], "élan, réserve": S["C réserve"],
               "bot unique + élan, top 20": (S["B top 20"] + S["C top 20"]) / 2, "bot unique + élan, réserve": (S["B réserve"] + S["C réserve"]) / 2}.items():
    r = exa(r)
    j = r.resample("1D").sum()
    e = (1 + j).cumprod()
    w = (1 + r).resample("W").prod() - 1
    out[nom] = {"sharpe": round(float(j.mean() / j.std() * 365 ** .5), 2), "par_an_pct": round(100 * float(e.iloc[-1] ** (365 / len(j)) - 1), 1),
                "pire_baisse_pct": round(100 * float((e / e.cummax()).min() - 1), 1), "semaines_gagnantes_pct": round(100 * float((w > 0).mean())),
                "semaine_moyenne_pct": round(100 * float(w.mean()), 2), "semaine_mediane_pct": round(100 * float(w.median()), 2), "meilleure": round(100 * float(w.max()), 1), "pire": round(100 * float(w.min()), 1),
                "par_an": {int(a): round(100 * float((1 + x).prod() - 1), 1) for a, x in j.groupby(j.index.year)}}
    print(nom, out[nom])
r = exa((S["B top 20"] + S["C top 20"]) / 2)
lignes = []
for L in (1, 5, 10, 20, 40, 80, 150, 300):
    g = p = n = 0
    fins = []
    for _, x in r.groupby(pd.Grouper(freq="W")):
        if len(x) < 40:
            continue
        e, n, etat = 1.0, n + 1, None
        for v in x.to_numpy():
            e *= 1 + L * v
            if e <= .1:
                etat, e = "ruine", 0
                break
            if e >= 7.25:
                etat = "but"
                break
        g, p = g + (etat == "but"), p + (etat == "ruine")
        fins.append(e)
    lignes.append({"taille_x": L, "semaines": n, "but_pct": round(100 * g / n, 1), "compte_vide_pct": round(100 * p / n, 1), "fin_mediane_pour_100": round(100 * float(np.median(fins)))})
    print(lignes[-1])
out["objectif_625"] = lignes
json.dump(out, open(os.path.join(ICI, "resultats", "semaine.json"), "w"), ensure_ascii=False, indent=1)
