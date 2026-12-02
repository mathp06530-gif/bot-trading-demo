"""Entraînement de l'armée : télécharge l'historique Capital.com (démo) et teste chaque soldat
sur chaque marché et chaque unité de temps, avec les vraies règles du direct :
  - entrée à l'ouverture de la bougie qui suit le signal ;
  - stop-loss à 1,5 ATR (élargi si Capital.com impose une distance minimale au stop garanti) ;
  - objectif (TP) à 1, 1,5, 2 ou 3 fois le stop ;
  - spread réel payé à chaque trade ; si stop et objectif sont touchés dans la même bougie, on compte le STOP.

Anti-triche : l'objectif est choisi sur les 70 % les plus anciens de l'historique, puis vérifié sur les 30 %
les plus récents, jamais vus pendant le choix. Seules les recrues gagnantes sur les DEUX périodes passent.

Lancé par GitHub Actions (.github/workflows/entrainement.yml). Écrit docs/armee/entrainement.json.
Hors ligne : python -m armee.entrainement --hors-ligne (relit les CSV déjà téléchargés).
"""
import csv
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from armee import reglages as R
from armee.agents import SOLDATS, NOMS, atr

RACINE = Path(__file__).resolve().parent.parent
DONNEES = RACINE / "donnees"
SORTIE = RACINE / "docs" / "armee" / "entrainement.json"


# --- Téléchargement -----------------------------------------------------------
def telecharger(api, epic, unite):
    minutes, jours = R.MINUTES[unite], R.JOURS_HISTORIQUE[unite]
    fin = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    debut = fin - timedelta(days=jours)
    pas = timedelta(minutes=minutes * 900)
    lignes, a, vides = {}, fin, 0
    while a > debut and vides < 4:
        de = max(a - pas, debut)
        try:
            prix = api.bougies_periode(epic, unite, de.strftime("%Y-%m-%dT%H:%M:%S"), a.strftime("%Y-%m-%dT%H:%M:%S"))
        except Exception as e:
            print(f"  {epic} {unite} {de:%Y-%m-%d} : {str(e)[:120]}")
            prix = []
        vides = vides + 1 if not prix else 0
        for b in prix:
            lignes[b["snapshotTimeUTC"]] = [b["snapshotTimeUTC"]] + [
                b[k].get(c) for k in ("openPrice", "highPrice", "lowPrice", "closePrice") for c in ("bid", "ask")]
        a = de
        time.sleep(0.15)
    chemin = DONNEES / f"{epic}_{unite}.csv"
    with open(chemin, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "o_b", "o_a", "h_b", "h_a", "l_b", "l_a", "c_b", "c_a"])
        for k in sorted(lignes):
            w.writerow(lignes[k])
    print(f"  {epic} {unite} : {len(lignes)} bougies")


def charger(epic, unite) -> pd.DataFrame | None:
    chemin = DONNEES / f"{epic}_{unite}.csv"
    if not chemin.exists():
        return None
    df = pd.read_csv(chemin, parse_dates=["date"])
    if len(df) < 500:
        return None
    for x in "ohlc":
        # l'historique ancien n'a parfois que le prix vendeur : on complète avec le spread habituel
        ecart = (df[f"{x}_a"] - df[f"{x}_b"]).median()
        df[f"{x}_a"] = df[f"{x}_a"].fillna(df[f"{x}_b"] + (ecart if ecart == ecart else 0))
        df[x] = (df[f"{x}_a"] + df[f"{x}_b"]) / 2
    df["spread"] = (df["c_a"] - df["c_b"]).clip(lower=0)
    df = df.dropna(subset=["o", "h", "l", "c"]).reset_index(drop=True)
    return df


def distance_min_stop(epic) -> tuple[float, str]:
    """Distance minimale du stop garanti chez Capital.com (valeur, unité)."""
    chemin = DONNEES / f"{epic}_marche.json"
    try:
        regle = json.loads(chemin.read_text())["dealingRules"]["minGuaranteedStopDistance"]
        return float(regle["value"]), regle.get("unit", "")
    except Exception:
        return 0.0, ""


# --- Simulation -----------------------------------------------------------------
def simuler(df, signaux, objectif_r, dist_min):
    """Renvoie la liste des trades : (indice entrée, indice sortie, résultat en R après spread)."""
    o, h, l, c = (df[x].to_numpy() for x in "ohlc")
    sp = df["spread"].to_numpy()
    a = atr(df, 14).to_numpy()
    sig = signaux.to_numpy()
    n = len(df)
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
        stop = entree - sens * dist
        but = entree + sens * objectif_r * dist
        res, j = None, i + 1
        while j < n:
            if sens > 0:
                if l[j] <= stop:
                    res = -1.0
                elif h[j] >= but:
                    res = objectif_r
            else:
                if h[j] >= stop:
                    res = -1.0
                elif l[j] <= but:
                    res = objectif_r
            if res is not None:
                break
            j += 1
        if res is None:   # encore ouvert à la fin de l'historique : on compte le prix du moment
            j = n - 1
            res = sens * (c[j] - entree) / dist
        trades.append((i + 1, j, res - sp[i] / dist))
        libre = j + 1
    return trades


def stats(trades):
    if not trades:
        return 0, 0.0, 0.0
    r = np.array([t[2] for t in trades])
    return len(r), float(r.mean()), float((r > 0).mean())


def entrainer():
    combos, recrues, tous_trades = [], [], []
    for epic in R.MARCHES:
        dmin = distance_min_stop(epic)
        for unite in R.UNITES:
            df = charger(epic, unite)
            if df is None:
                continue
            coupe = int(len(df) * R.PART_ENTRAINEMENT)
            date_coupe = df["date"].iloc[coupe]
            for nom, soldat in SOLDATS.items():
                sig = soldat(df[["o", "h", "l", "c"]])
                meilleur = None
                par_objectif = {}
                for k in R.OBJECTIFS_R:
                    tr = simuler(df, sig, k, dmin)
                    ent = [t for t in tr if t[0] < coupe and t[1] < coupe]
                    ctl = [t for t in tr if t[0] >= coupe]
                    par_objectif[k] = (ent, ctl)
                    n_e, g_e, _ = stats(ent)
                    if n_e >= R.TRADES_MIN_ENTRAINEMENT and (meilleur is None or g_e > meilleur[1]):
                        meilleur = (k, g_e)
                if meilleur is None:
                    continue
                k = meilleur[0]
                ent, ctl = par_objectif[k]
                n_e, g_e, v_e = stats(ent)
                n_c, g_c, v_c = stats(ctl)
                jours_ctl = max((df["date"].iloc[-1] - date_coupe).days, 1)
                ok = g_e >= R.GAIN_MIN_R and g_c >= R.GAIN_MIN_R and n_c >= R.TRADES_MIN_CONTROLE
                ligne = {
                    "marche": epic, "unite": unite, "soldat": nom, "nom": NOMS[nom], "objectif_r": k,
                    "trades_entrainement": n_e, "gain_r_entrainement": round(g_e, 3), "reussite_entrainement": round(v_e, 3),
                    "trades_controle": n_c, "gain_r_controle": round(g_c, 3), "reussite_controle": round(v_c, 3),
                    "trades_par_semaine": round(n_c / jours_ctl * 7, 1),
                    "euros_par_trade_controle": round(g_c * R.RISQUE_EUR, 2),
                    "recrue": ok, "score": round(min(g_e, g_c), 3),
                }
                combos.append(ligne)
                if ok:
                    recrues.append(ligne)
                    for t in ctl:
                        tous_trades.append((df["date"].iloc[t[0]], df["date"].iloc[min(t[1], len(df) - 1)],
                                            epic, t[2], ligne["score"]))
                print(f"{epic:10s} {unite:9s} {nom:10s} TP {k}R  entr. {n_e:4d} tr {g_e:+.3f}R  "
                      f"contrôle {n_c:4d} tr {g_c:+.3f}R  {'RECRUE' if ok else ''}")
    return combos, recrues, tous_trades


def armee_sur_controle(tous_trades):
    """Rejoue toutes les recrues ensemble sur la période de contrôle, avec les règles du direct
    (5 positions max, une par marché, 5 € de risque par trade) et découpe le résultat en semaines."""
    tous_trades.sort(key=lambda t: (t[0], -t[4]))
    ouverts, pris = [], []
    for entree, sortie, epic, r, _ in tous_trades:
        ouverts = [o for o in ouverts if o[1] > entree]
        if len(ouverts) >= R.POSITIONS_MAX or any(o[2] == epic for o in ouverts):
            continue
        ouverts.append((entree, sortie, epic))
        pris.append((sortie, r * R.RISQUE_EUR))
    if not pris:
        return {}
    s = pd.Series([p[1] for p in pris], index=pd.to_datetime([p[0] for p in pris], utc=True)).sort_index()
    semaines = s.resample("W").sum()
    semaines = semaines[semaines.index <= s.index.max() + pd.Timedelta(days=7)]
    nb = s.resample("W").count()
    return {
        "trades": int(len(s)), "euros_total": round(float(s.sum()), 2),
        "semaines": int(len(semaines)), "semaines_positives": int((semaines > 0).sum()),
        "semaine_moyenne": round(float(semaines.mean()), 2), "semaine_mediane": round(float(semaines.median()), 2),
        "meilleure_semaine": round(float(semaines.max()), 2), "pire_semaine": round(float(semaines.min()), 2),
        "trades_par_semaine": round(float(nb.mean()), 1),
        "pire_serie_eur": round(float((s.cumsum() - s.cumsum().cummax()).min()), 2),
        "detail": [{"semaine": d.strftime("%Y-%m-%d"), "euros": round(float(v), 2)} for d, v in semaines.items()],
    }


def principal():
    DONNEES.mkdir(exist_ok=True)
    if "--hors-ligne" not in sys.argv:
        from armee.capital import CapitalDemo
        api = CapitalDemo(*(os.getenv(n, "").strip() for n in ("CAPITAL_API_KEY", "CAPITAL_IDENTIFIER", "CAPITAL_PASSWORD")))
        api.connexion()
        for epic in R.MARCHES:
            try:
                (DONNEES / f"{epic}_marche.json").write_text(json.dumps(api.marche(epic)))
            except Exception as e:
                print(f"{epic} : marché introuvable ({str(e)[:100]})")
                continue
            for unite in R.UNITES:
                telecharger(api, epic, unite)
        api.deconnexion()
    combos, recrues, tous_trades = entrainer()
    recrues.sort(key=lambda x: -x["score"])
    resultat = {
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
        "regles": {"risque_eur": R.RISQUE_EUR, "stop_atr": R.STOP_ATR, "objectifs_r": R.OBJECTIFS_R,
                   "positions_max": R.POSITIONS_MAX, "levier": R.LEVIER, "part_entrainement": R.PART_ENTRAINEMENT,
                   "gain_min_r": R.GAIN_MIN_R},
        "nb_testes": len(combos), "nb_recrues": len(recrues),
        "recrues": recrues,
        "armee_controle": armee_sur_controle(tous_trades),
        "tous": sorted(combos, key=lambda x: -x["score"]),
    }
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(json.dumps(resultat, indent=1, ensure_ascii=False))
    print(f"\n{len(recrues)} recrues sur {len(combos)} essais. Armée sur la période de contrôle : "
          f"{json.dumps({k: v for k, v in resultat['armee_controle'].items() if k != 'detail'}, ensure_ascii=False)}")


if __name__ == "__main__":
    principal()
