"""Labo des sorties : faut-il protéger les gains des recrues (objectif plus proche, stop au prix d'entrée,
garder une partie du meilleur gain) ?

Pourquoi : le 03/12, la recrue Élan sur l'or est montée à +10,34 € (~2 fois le risque), n'a pas touché son
objectif (3 fois le risque) et a fini au stop (-4,99 €) dans la nuit.

Méthode (mêmes règles que l'entraînement, armee/entrainement.py) :
  - mêmes recrues, mêmes signaux, entrée à l'ouverture de la bougie suivante, spread réel payé ;
  - stop garanti : sortie exactement au niveau du stop ; si stop et objectif sont dans la même bougie : STOP ;
  - le stop n'est déplacé qu'à la FERMETURE d'une bougie et ne sert qu'à partir de la bougie suivante
    (on ne sait pas dans quel ordre le haut et le bas ont été touchés) ; il respecte la distance minimale
    du stop garanti Capital.com par rapport au prix du moment ;
  - anti-triche : 70 % les plus anciens = période d'entraînement, 30 % récents = contrôle jamais vu.
    Une règle n'est retenue que si elle bat la règle actuelle sur les DEUX périodes.

Lancé par .github/workflows/sorties.yml. Écrit docs/armee/sorties.json.
"""
import json
import math
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from armee import reglages as R
from armee.agents import SOLDATS, atr
from armee.entrainement import DONNEES, charger, distance_min_stop, telecharger, armee_sur_controle

RACINE = Path(__file__).resolve().parent.parent
ENTRAINEMENT = RACINE / "docs" / "armee" / "entrainement.json"
SORTIE = RACINE / "docs" / "armee" / "sorties.json"

# Règles testées. tp : None = objectif choisi par l'entraînement ; un nombre = objectif plafonné à ce nombre
# de fois le risque ; "aucun" = pas d'objectif. be : stop au prix d'entrée après +X R.
# garde : (après +X R, garder P du meilleur gain). suiveur : (après +X R, stop à D R sous le meilleur prix).
REGLES = {
    "actuelle": {},
    "objectif max 1 R": {"tp": 1.0},
    "objectif max 1,5 R": {"tp": 1.5},
    "objectif max 2 R": {"tp": 2.0},
    "entrée après +1 R": {"be": 1.0},
    "entrée après +1,5 R": {"be": 1.5},
    "garde 50 % après +1 R": {"garde": (1.0, 0.5)},
    "garde 50 % après +1,5 R": {"garde": (1.5, 0.5)},
    "garde 70 % après +1,5 R": {"garde": (1.5, 0.7)},
    "garde 50 % après +2 R": {"garde": (2.0, 0.5)},
    "suiveur 1 R après +1 R": {"suiveur": (1.0, 1.0)},
    "suiveur 1,5 R après +1,5 R": {"suiveur": (1.5, 1.5)},
    "entrée +1 R puis garde 50 % +2 R": {"be": 1.0, "garde": (2.0, 0.5)},
    "sans objectif, garde 50 % après +1,5 R": {"tp": "aucun", "garde": (1.5, 0.5)},
    "sans objectif, suiveur 1,5 R après +1,5 R": {"tp": "aucun", "suiveur": (1.5, 1.5)},
    # Voisins de la règle gagnante (vérifier qu'elle ne gagne pas par chance) :
    "sans objectif, suiveur 1 R après +1 R": {"tp": "aucun", "suiveur": (1.0, 1.0)},
    "sans objectif, suiveur 1,25 R après +1,25 R": {"tp": "aucun", "suiveur": (1.25, 1.25)},
    "sans objectif, suiveur 1,5 R après +1 R": {"tp": "aucun", "suiveur": (1.0, 1.5)},
    "sans objectif, suiveur 1,5 R après +2 R": {"tp": "aucun", "suiveur": (2.0, 1.5)},
    "sans objectif, suiveur 2 R après +2 R": {"tp": "aucun", "suiveur": (2.0, 2.0)},
    "sans objectif, suiveur 2 R après +1,5 R": {"tp": "aucun", "suiveur": (1.5, 2.0)},
    "objectif max 5 R, suiveur 1,5 R après +1,5 R": {"tp": 5.0, "suiveur": (1.5, 1.5)},
}


def simuler(df, signaux, objectif_r, dist_min, regle):
    """Trades (indice entrée, indice sortie, résultat en R après spread, meilleur gain atteint en R)."""
    o, h, l, c = (df[x].to_numpy() for x in "ohlc")
    sp = df["spread"].to_numpy()
    a = atr(df, 14).to_numpy()
    sig = signaux.to_numpy()
    n = len(df)
    tp = regle.get("tp")
    if tp is None:
        tp_r = objectif_r
    elif tp == "aucun":
        tp_r = math.inf
    else:
        tp_r = min(objectif_r, tp)
    trades, libre = [], 0
    for i in np.flatnonzero(sig):
        if i < 200 or i + 1 >= n or i + 1 < libre:
            continue
        sens = sig[i]
        entree = o[i + 1]
        dmin = dist_min[0] * entree / 100 if dist_min[1] == "PERCENTAGE" else dist_min[0]
        dist = max(R.STOP_ATR * a[i], dmin * 1.1)
        if not dist > 0:
            continue
        stop_r = -1.0                       # stop exprimé en R depuis l'entrée (dans le sens du trade)
        meilleur = 0.0
        res, j = None, i + 1
        while j < n:
            haut = sens * ((h[j] if sens > 0 else l[j]) - entree) / dist
            bas = sens * ((l[j] if sens > 0 else h[j]) - entree) / dist
            if bas <= stop_r:
                res = stop_r
            elif haut >= tp_r:
                res = tp_r
            if res is not None:
                break
            meilleur = max(meilleur, haut)
            nouveau = stop_r
            if "be" in regle and meilleur >= regle["be"]:
                nouveau = max(nouveau, 0.0)
            if "garde" in regle and meilleur >= regle["garde"][0]:
                nouveau = max(nouveau, regle["garde"][1] * meilleur)
            if "suiveur" in regle and meilleur >= regle["suiveur"][0]:
                nouveau = max(nouveau, meilleur - regle["suiveur"][1])
            if nouveau > stop_r:
                # Capital.com : le stop garanti doit rester à une distance minimale du prix du moment.
                actuel = sens * (c[j] - entree) / dist
                nouveau = min(nouveau, actuel - dmin / dist)
                stop_r = max(stop_r, nouveau)
            j += 1
        if res is None:
            j = n - 1
            res = sens * (c[j] - entree) / dist
        trades.append((i + 1, j, res - sp[i] / dist, meilleur))
        libre = j + 1
    return trades


def resume(trades):
    if not trades:
        return {"trades": 0, "total_r": 0.0, "moyenne_r": 0.0, "reussite": 0.0, "pire_serie_r": 0.0}
    r = np.array([t[2] for t in trades])
    cum = np.cumsum(r)
    return {"trades": int(len(r)), "total_r": round(float(r.sum()), 2), "moyenne_r": round(float(r.mean()), 3),
            "reussite": round(float((r > 0).mean()), 3),
            "pire_serie_r": round(float((cum - np.maximum.accumulate(cum)).min()), 2),
            "rendus_r": round(float(sum(t[3] for t in trades if t[2] <= -0.9 and t[3] >= 1.0)), 1)}


def principal():
    recrues = json.loads(ENTRAINEMENT.read_text())["recrues"]
    graphiques = sorted({(r["marche"], r["unite"]) for r in recrues})
    DONNEES.mkdir(exist_ok=True)
    if "--hors-ligne" not in sys.argv:
        from armee.capital import CapitalDemo
        api = CapitalDemo(*(os.getenv(n, "").strip() for n in ("CAPITAL_API_KEY", "CAPITAL_IDENTIFIER", "CAPITAL_PASSWORD")))
        api.connexion()
        for epic in sorted({g[0] for g in graphiques}):
            (DONNEES / f"{epic}_marche.json").write_text(json.dumps(api.marche(epic)))
        for epic, unite in graphiques:
            telecharger(api, epic, unite)
        api.deconnexion()

    resultats = {nom: {"par_recrue": [], "ent": [], "ctl": [], "armee_ent": [], "armee_ctl": []} for nom in REGLES}
    for r in recrues:
        df = charger(r["marche"], r["unite"])
        if df is None:
            continue
        coupe = int(len(df) * R.PART_ENTRAINEMENT)
        sig = SOLDATS[r["soldat"]](df[["o", "h", "l", "c"]])
        dmin = distance_min_stop(r["marche"])
        for nom, regle in REGLES.items():
            tr = simuler(df, sig, r["objectif_r"], dmin, regle)
            ent = [t for t in tr if t[0] < coupe and t[1] < coupe]
            ctl = [t for t in tr if t[0] >= coupe]
            x = resultats[nom]
            x["ent"] += ent
            x["ctl"] += ctl
            for liste, cible in ((ent, "armee_ent"), (ctl, "armee_ctl")):
                for t in liste:
                    x[cible].append((df["date"].iloc[t[0]], df["date"].iloc[min(t[1], len(df) - 1)],
                                     r["marche"], t[2], r["score"]))
            x["par_recrue"].append({"recrue": f"{r['marche']} {r['unite']} {r['soldat']} (TP {r['objectif_r']} R)",
                                    "entrainement": resume(ent), "controle": resume(ctl)})

    ref = resultats["actuelle"]
    ref_e, ref_c = resume(ref["ent"])["total_r"], resume(ref["ctl"])["total_r"]
    sortie = {"date": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "regles": {}}
    print(f"{'règle':45s} {'entr. R':>9s} {'contrôle R':>11s} {'contrôle €/sem':>15s} {'pire série €':>13s}")
    for nom, x in resultats.items():
        e, c = resume(x["ent"]), resume(x["ctl"])
        armee = armee_sur_controle(x["armee_ctl"])
        mieux = sum(1 for p, q in zip(x["par_recrue"], ref["par_recrue"])
                    if p["controle"]["total_r"] > q["controle"]["total_r"])
        sortie["regles"][nom] = {
            "entrainement": e, "controle": c,
            "bat_actuelle_sur_les_2": e["total_r"] > ref_e and c["total_r"] > ref_c,
            "recrues_ameliorees_controle": mieux,
            "armee_controle": {k: v for k, v in armee.items() if k != "detail"},
            "par_recrue": x["par_recrue"],
        }
        print(f"{nom:45s} {e['total_r']:+9.1f} {c['total_r']:+11.1f} {armee.get('semaine_moyenne', 0):+15.2f} "
              f"{armee.get('pire_serie_eur', 0):+13.2f}  {'OUI' if sortie['regles'][nom]['bat_actuelle_sur_les_2'] else ''}")
    SORTIE.write_text(json.dumps(sortie, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    principal()
