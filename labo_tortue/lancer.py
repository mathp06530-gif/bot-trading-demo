"""python -m labo_tortue.lancer : tous les tests, écrit RESULTATS.md et resultats.json (environ 1 minute)."""
import json
import os
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import replace

import numpy as np
import pandas as pd

from .donnees import CRYPTOS, MARCHES, VIDEO, bougies, chemins_1h, frais, melanger
from .strategie import Marche, Reglages, seul

ICI = os.path.dirname(__file__)
CLASSIQUES = [m for m in MARCHES if m not in CRYPTOS]
PERIODES = {"classiques": (("2010-06-01", "2018-01-01"), ("2018-01-01", "2027-01-01")),
            "cryptos": (("2018-01-01", "2022-01-01"), ("2022-01-01", "2027-01-01"))}
VARIANTES = {
    "Vidéo : Système 1 exact": Reglages(),
    "Système 2 (55 j / 20 j)": Reglages(systeme=2),
    "Système 1 sans filtre": Reglages(filtre=False),
    "Système 1, 1 seule unité": Reglages(unites_max=1),
    "Système 2, 1 seule unité": Reglages(systeme=2, unites_max=1),
    "Système 1, achats seulement": Reglages(ventes=False),
    "Système 2, achats seulement": Reglages(systeme=2, ventes=False),
}


def mesures(courbe, trades, annees):
    c = np.asarray(courbe, float)
    creux = (1 - c / np.maximum.accumulate(c)).max() if len(c) else 0
    fin = c[-1] / c[0] if len(c) else 1
    r = np.array([t["r"] for t in trades])
    return dict(resultat=100 * (fin - 1), par_an=100 * (max(fin, 1e-9) ** (1 / annees) - 1), creux=100 * creux,
                trades=len(r), gagnants=100 * float((r > 0).mean()) if len(r) else 0, r=float(r.mean()) if len(r) else 0)


def coupe(df, debut, fin):
    """Garde 400 jours avant le début pour remplir les canaux et le filtre."""
    return df[pd.Timestamp(debut) - pd.Timedelta(days=400):fin]


def un_marche(nom, reglages, debut, fin, graine=None, avec_frais=True):
    df = bougies(nom)
    if graine is not None:
        df = melanger(df, graine)
    df = coupe(df, debut, fin)
    kw = dict(frais=frais(nom)) if avec_frais else {}
    courbe, trades = seul(df, reglages, debut=debut, **kw)
    a = (df.index[-1] - max(df.index[0], pd.Timestamp(debut))).days / 365.25
    return mesures(np.concatenate([[100_000], courbe]), trades, a)


def portefeuille(noms, reglages, debut, fin, max_par_sens=12, graine=None, heure=False,
                 frais_x=1.0, par_annee=False):
    """Un seul compte pour tous les marchés, 12 unités au plus dans le même sens (règle de 1983)."""
    dfs = {}
    for k, n in enumerate(noms):
        d = bougies(n)
        dfs[n] = coupe(d if graine is None else melanger(d, 1000 * graine + k), debut, fin)
    ms = {}
    for n, d in dfs.items():
        f = replace(frais(n), aller_retour=frais(n).aller_retour * frais_x)
        ms[n] = Marche(d.open, d.high, d.low, d.close, d.index.values, reglages, f,
                       chemins_1h(n, d.index) if heure else None)
    pos = {n: {t: i for i, t in enumerate(d.index)} for n, d in dfs.items()}
    capital, courbe, dates = 1.0, [1.0], [pd.Timestamp(debut)]
    jours = sorted(set().union(*(d.index for d in dfs.values())))
    for t in jours:
        trade = t >= pd.Timestamp(debut)
        base, gain = max(capital, 0.0), 0.0
        for n, m in ms.items():
            i = pos[n].get(t)
            if i is None:
                continue
            place = (lambda s: sum(len(x.unites) for x in ms.values() if x.sens == s) < max_par_sens) if trade \
                else (lambda s: False)
            gain += m.jour(i, base, place)
        if trade:
            capital += gain
            courbe.append(capital)
            dates.append(t)
            if capital <= 0.02:
                break
    a = (jours[-1] - max(jours[0], pd.Timestamp(debut))).days / 365.25
    m = mesures(courbe, [t for m in ms.values() for t in m.trades], a)
    if par_annee:
        fin_an = pd.Series(courbe, index=dates).groupby(lambda t: t.year).last()
        avant = fin_an.shift(1, fill_value=1.0)
        m.update({f"an_{y}": 100 * (fin_an[y] / avant[y] - 1) for y in fin_an.index})
    return m


def _tache(x):
    f, args, kw = x
    return globals()[f](*args, **kw)


def main():
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(bougies, MARCHES))
    taches, cles = [], []

    def ajoute(cle, f, *args, **kw):
        cles.append(cle)
        taches.append((f, args, kw))
    S1 = Reglages()
    for m in VIDEO + ["Nasdaq 100"]:
        ajoute(("video", m), "un_marche", m, S1, "2018-01-01", "2026-06-30")
        ajoute(("video_sans_frais", m), "un_marche", m, S1, "2018-01-01", "2026-06-30", avec_frais=False)
    for m in MARCHES:
        p = PERIODES["cryptos" if m in CRYPTOS else "classiques"]
        for k, (d, f) in enumerate(p):
            for v in ("Vidéo : Système 1 exact", "Système 2 (55 j / 20 j)"):
                ajoute(("marche", m, v, k), "un_marche", m, VARIANTES[v], d, f)
    paniers = {"5 marchés de la vidéo": (VIDEO, "classiques"), "18 marchés classiques": (CLASSIQUES, "classiques"),
               "10 cryptos": (CRYPTOS, "cryptos")}
    for pn, (noms, per) in paniers.items():
        for v, r in VARIANTES.items():
            for k, (d, f) in enumerate(PERIODES[per]):
                for risque in (0.01, 0.0025):
                    ajoute(("panier", pn, v, k, risque), "portefeuille", noms, replace(r, risque=risque), d, f)
        for v in ("Vidéo : Système 1 exact", "Système 1, 1 seule unité"):
            for g in range(20 if per == "cryptos" else 8):
                ajoute(("hasard", pn, v, g), "portefeuille", noms, replace(VARIANTES[v], risque=0.0025),
                       *PERIODES[per][1], graine=g + 1)
    # vérifications sur les cryptos : vrai ordre des prix heure par heure, frais triplés, année par année
    for v in ("Vidéo : Système 1 exact", "Système 1, 1 seule unité", "Système 2 (55 j / 20 j)"):
        r, exam = replace(VARIANTES[v], risque=0.0025), PERIODES["cryptos"][1]
        ajoute(("cryptos_1h", v), "portefeuille", CRYPTOS, r, *exam, heure=True)
        ajoute(("cryptos_frais_x3", v), "portefeuille", CRYPTOS, r, *exam, frais_x=3.0)
        ajoute(("cryptos_annees", v), "portefeuille", CRYPTOS, r, *exam, par_annee=True)
    with ThreadPoolExecutor(10) as ex:
        list(ex.map(lambda m: chemins_1h(m, bougies(m).index), CRYPTOS))
    with ProcessPoolExecutor() as ex:
        res = list(ex.map(_tache, taches, chunksize=2))
    json.dump([dict(cle=list(c), **{k: round(v, 3) for k, v in r.items()}) for c, r in zip(cles, res)],
              open(os.path.join(ICI, "resultats.json"), "w"), ensure_ascii=False, indent=0)
    for c, r in zip(cles, res):
        print(" | ".join(map(str, c)), "|", " ".join(f"{k}={v:.2f}" for k, v in r.items()))


if __name__ == "__main__":
    main()
