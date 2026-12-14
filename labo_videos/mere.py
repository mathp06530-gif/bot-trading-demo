"""Stratégie mère : fait voter les règles qui tiennent en développement.

Choix fait UNIQUEMENT sur le développement (jusqu'à fin 2022). L'examen 2023-2026 n'est lu qu'à la fin,
une seule fois : c'est ce chiffre-là qui compte (sinon on se trompe soi-même par surapprentissage).
Vote : on n'entre que si au moins k règles de la même unité de temps donnent le même sens sur la même bougie
(= moins de trades, placés plus précisément). Stop/objectif = ceux de la règle la meilleure en développement.
"""
import numpy as np
import pandas as pd

from .donnees import MARCHES, bougies
from .tester import COUPURE, _resume, signaux, simuler


def _tester_vote(groupe, k, unite):
    chef = max(groupe, key=lambda l: l["resultat"]["developpement_2018_2022"]["moy_pct"])["strategie"]
    dev, exa = [], []
    for m in MARCHES:
        df = bougies(m, unite)
        votes = {1: np.zeros(len(df), int), -1: np.zeros(len(df), int)}
        for l in groupe:
            s = signaux(df, l["strategie"])
            votes[1] += s[1]
            votes[-1] += s[-1]
        sig = {1: (votes[1] >= k) & (votes[-1] == 0), -1: (votes[-1] >= k) & (votes[1] == 0)}
        t = simuler(df, chef, sig)
        dev.append(t[t.date < COUPURE])
        exa.append(t[t.date >= COUPURE])
    return _resume(pd.concat(dev)), _resume(pd.concat(exa)), chef.get("nom")


def fabriquer_mere(lignes):
    bonnes = [l for l in lignes if l["resultat"].get("verdict") in ("CONFIRMÉE", "tient en dev, rate l'examen")]
    if len(bonnes) < 2:
        return {"texte": f"{len(bonnes)} règle(s) tiennent en développement pour l'instant : il en faut au moins 2 "
                         "pour fabriquer la stratégie mère. Elle se construira toute seule quand les vidéos arriveront."}
    par_unite = {}
    for l in bonnes:
        par_unite.setdefault(l["resultat"]["unite"], []).append(l)
    essais = []
    for unite, groupe in par_unite.items():
        for k in range(1, len(groupe) + 1):
            d, e, chef = _tester_vote(groupe, k, unite)
            essais.append({"unite": unite, "regles": [l["nom"] for l in groupe], "k": k, "chef": chef,
                           "dev": d, "examen": e})
    candidats = [x for x in essais if x["dev"]["trades"] >= 30]
    if not candidats:
        return {"essais": essais, "texte": "Aucune combinaison n'a assez de trades en développement."}
    choix = max(candidats, key=lambda x: x["dev"]["moy_pct"])  # choisi sur le DEV seulement
    d, e = choix["dev"], choix["examen"]
    texte = (f"Choisie sur le développement : unité {choix['unite']}, entrer quand au moins {choix['k']} règle(s) "
             f"sur {len(choix['regles'])} sont d'accord ({', '.join(map(str, choix['regles']))}) ; "
             f"stop/objectif de « {choix['chef']} ».\n\n"
             f"- Développement : {d['trades']} trades, {d['moy_pct']} % par trade, {d['gagnants_pct']} % gagnants\n"
             f"- **Examen 2023-2026 (jamais vu)** : {e['trades']} trades, {e['moy_pct']} % par trade, "
             f"{e['gagnants_pct']} % gagnants → {'TIENT' if e['moy_pct'] > 0 and e['trades'] >= 15 else 'NE TIENT PAS'}")
    return {"choix": choix, "essais": essais, "texte": texte}
