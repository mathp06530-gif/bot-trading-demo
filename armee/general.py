"""Le général de l'armée : un tour en direct sur le compte DÉMO Capital.com.

À chaque tour :
  1. il lit la liste des recrues (soldats qui ont réussi l'entraînement, docs/armee/entrainement.json) ;
  2. pour chaque marché, dès qu'une nouvelle bougie se ferme, chaque recrue lit le graphique ;
  3. il classe les signaux du moment par score d'entraînement et prend les meilleurs
     (5 positions max, une par marché) ;
  4. chaque ordre part avec son stop-loss et son objectif (TP) posés chez Capital.com,
     et une taille calculée pour perdre 5 € maximum si le stop est touché ;
  5. il enregistre tout dans docs/armee/etat.json (lu par la page de suivi).
"""
import json
import math
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

from armee import reglages as R
from armee.agents import SOLDATS, NOMS, atr
from armee.capital import CapitalDemo

RACINE = Path(__file__).resolve().parent.parent
ETAT = RACINE / "docs" / "armee" / "etat.json"
ENTRAINEMENT = RACINE / "docs" / "armee" / "entrainement.json"


def maintenant():
    return datetime.now(timezone.utc)


def lire(chemin, defaut):
    try:
        return json.loads(chemin.read_text())
    except Exception:
        return defaut


def bougies_fermees(api, epic, unite):
    liste = api.bougies(epic, unite, 260)
    lignes = []
    for b in liste:
        lignes.append({"date": b["snapshotTimeUTC"],
                       **{x: (b[k]["bid"] + b[k]["ask"]) / 2 for x, k in
                          (("o", "openPrice"), ("h", "highPrice"), ("l", "lowPrice"), ("c", "closePrice"))}})
    df = pd.DataFrame(lignes)
    if df.empty:
        return df
    df["date"] = pd.to_datetime(df["date"], utc=True)
    # la dernière bougie est encore en train de se former : on ne l'utilise pas
    if df["date"].iloc[-1] + timedelta(minutes=R.MINUTES[unite]) > maintenant():
        df = df.iloc[:-1]
    return df.reset_index(drop=True)


def conversion(api, marche, devise_compte, cache):
    """Combien d'euros (devise du compte) vaut 1 point de prix pour une taille de 1."""
    devise = marche["instrument"].get("currency", devise_compte)
    lot = float(marche["instrument"].get("lotSize") or 1)
    if devise == devise_compte:
        return lot
    if devise not in cache:
        s = api.marche(f"{devise_compte}{devise}")["snapshot"]
        cache[devise] = (float(s["bid"]) + float(s["offer"])) / 2
    return lot / cache[devise]


def taille_pour_risque(marche, distance, valeur_point):
    regles = marche["dealingRules"]
    mini = float(regles["minDealSize"]["value"])
    pas = float((regles.get("minSizeIncrement") or {}).get("value") or mini)
    brute = R.RISQUE_EUR / (distance * valeur_point)
    taille = math.floor(brute / pas + 1e-9) * pas
    decimales = max(0, -int(math.floor(math.log10(pas)))) if pas < 1 else 0
    taille = round(taille, decimales)
    return taille if taille >= mini else 0.0, mini


def tour():
    etat = lire(ETAT, {})
    entrainement = lire(ENTRAINEMENT, {})
    recrues = entrainement.get("recrues", [])
    journal = etat.setdefault("journal", [])
    ordres = etat.setdefault("ordres", [])
    vues = etat.setdefault("derniere_bougie", {})

    def noter(msg):
        journal.insert(0, {"date": maintenant().strftime("%Y-%m-%dT%H:%MZ"), "message": msg})
        del journal[200:]
        print(msg)

    api = CapitalDemo(*(os.getenv(n, "").strip() for n in ("CAPITAL_API_KEY", "CAPITAL_IDENTIFIER", "CAPITAL_PASSWORD")))
    api.connexion()
    try:
        api.sans_couverture()
        aujourdhui = maintenant().strftime("%Y-%m-%d")
        if etat.get("levier_regle_le") != aujourdhui:
            try:
                etat["levier"] = api.regler_levier(R.LEVIER)
                noter("Levier réglé : " + ", ".join(f"{k.lower()} x{v}" for k, v in etat["levier"].items()))
            except Exception as e:
                noter(f"Levier non modifiable par l'API ({str(e)[:120]})")
            etat["levier_regle_le"] = aujourdhui

        compte = api.compte()
        devise = compte.get("currency", "EUR")
        solde = compte.get("balance", {})
        etat["compte"] = {"solde": solde.get("balance"), "latent": solde.get("profitLoss"),
                          "disponible": solde.get("available"), "devise": devise}
        if "depart" not in etat:
            etat["depart"] = {"date": maintenant().strftime("%Y-%m-%dT%H:%M:%SZ"),
                              "solde": solde.get("balance")}
            noter(f"Début du test de 7 jours avec {solde.get('balance')} {devise}.")

        disponible = float(solde.get("available") or 0)
        positions = api.positions()
        ouverts = {p["market"]["epic"]: p for p in positions}
        etat["positions"] = [{
            "marche": p["market"]["epic"], "nom": p["market"].get("instrumentName"),
            "sens": p["position"]["direction"], "taille": p["position"]["size"],
            "prix_entree": p["position"]["level"], "stop": p["position"].get("stopLevel"),
            "objectif": p["position"].get("profitLevel"), "latent": p["position"].get("upl"),
            "ouverte_le": p["position"].get("createdDateUTC"), "deal_id": p["position"]["dealId"],
            "soldat": next((o["soldat"] for o in ordres if o.get("deal_id") == p["position"]["dealId"]), None),
        } for p in positions]

        # --- Les recrues lisent les graphiques ---
        candidats = []
        par_graphique = {}
        for r in recrues:
            par_graphique.setdefault((r["marche"], r["unite"]), []).append(r)
        for (epic, unite), liste in par_graphique.items():
            cle = f"{epic}|{unite}"
            try:
                df = bougies_fermees(api, epic, unite)
            except Exception as e:
                print(f"{cle} : bougies indisponibles ({str(e)[:100]})")
                continue
            if len(df) < 210:
                continue
            derniere = df["date"].iloc[-1].strftime("%Y-%m-%dT%H:%MZ")
            if vues.get(cle) == derniere:
                continue        # bougie déjà analysée
            vues[cle] = derniere
            for r in liste:
                s = int(SOLDATS[r["soldat"]](df[["o", "h", "l", "c"]]).iloc[-1])
                if s:
                    candidats.append({**r, "sens": "BUY" if s > 0 else "SELL",
                                      "atr": float(atr(df, 14).iloc[-1]), "bougie": derniere})

        # --- Le général choisit ---
        candidats.sort(key=lambda c: -c["score"])
        cache = {}
        for c in candidats:
            epic = c["marche"]
            texte = f"{NOMS[c['soldat']]} sur {epic} ({c['unite']}) : {'achat' if c['sens'] == 'BUY' else 'vente'}"
            if epic in ouverts:
                noter(texte + " ignoré, position déjà ouverte sur ce marché.")
                continue
            if len(ouverts) >= R.POSITIONS_MAX:
                noter(texte + f" ignoré, déjà {R.POSITIONS_MAX} positions ouvertes.")
                continue
            try:
                marche = api.marche(epic)
                snap = marche["snapshot"]
                if snap.get("marketStatus") != "TRADEABLE":
                    noter(texte + " ignoré, marché fermé.")
                    continue
                prix = (float(snap["bid"]) + float(snap["offer"])) / 2
                regle = marche["dealingRules"]["minGuaranteedStopDistance"]
                dmin = float(regle["value"]) * (prix / 100 if regle.get("unit") == "PERCENTAGE" else 1)
                distance = max(R.STOP_ATR * c["atr"], dmin * 1.1)
                valeur_point = conversion(api, marche, devise, cache)
                taille, mini = taille_pour_risque(marche, distance, valeur_point)
                # Marge : avec ~90 € et le levier x10, on ne peut pas ouvrir n'importe quelle taille.
                # Sinon Capital.com refuse l'ordre (RC_NOT_ENOUGH_MARGIN). On réduit la taille pour tenir
                # dans 90 % de l'argent disponible : la perte au stop est alors PLUS PETITE que 5 €.
                inst = marche["instrument"]
                facteur = float(inst.get("marginFactor") or 0) / 100 if inst.get("marginFactorUnit", "PERCENTAGE") == "PERCENTAGE" else 0
                if not facteur:
                    facteur = 1 / R.LEVIER
                facteur = max(facteur, 1 / R.LEVIER)   # le levier x10 du compte impose au moins 10 % de marge
                marge_unite = prix * valeur_point * facteur
                if taille > 0 and marge_unite > 0 and taille * marge_unite > 0.9 * disponible:
                    pas = float((marche["dealingRules"].get("minSizeIncrement") or {}).get("value") or mini)
                    reduite = math.floor(0.9 * disponible / marge_unite / pas + 1e-9) * pas
                    reduite = round(reduite, max(0, -int(math.floor(math.log10(pas)))) if pas < 1 else 0)
                    if reduite < mini:
                        noter(texte + f" ignoré : pas assez de marge (il faudrait {mini * marge_unite:.2f} € "
                                      f"pour la plus petite taille, {disponible:.2f} € disponibles).")
                        continue
                    taille = reduite
                if taille <= 0:
                    noter(texte + f" ignoré : la plus petite taille ({mini}) risquerait "
                                  f"{mini * distance * valeur_point:.2f} €, plus que {R.RISQUE_EUR:.0f} €.")
                    continue
                objectif = c["objectif_r"] * distance
                rep = api.ouvrir(epic, c["sens"], taille, prix=prix, stop_distance=distance, objectif_distance=objectif)
                statut = rep.get("dealStatus")
                deal_id = (rep.get("affectedDeals") or [{}])[0].get("dealId") or rep.get("dealId")
                risque = round(taille * distance * valeur_point, 2)
                ordres.insert(0, {
                    "date": maintenant().strftime("%Y-%m-%dT%H:%MZ"), "marche": epic, "unite": c["unite"],
                    "soldat": c["soldat"], "sens": c["sens"], "taille": taille, "prix": rep.get("level", prix),
                    "stop": rep.get("stopLevel"), "objectif": rep.get("profitLevel"), "risque_eur": risque,
                    "gain_vise_eur": round(risque * c["objectif_r"], 2), "statut": statut, "deal_id": deal_id,
                    "raison": rep.get("reason") or rep.get("rejectReason"),
                })
                if statut == "ACCEPTED":
                    ouverts[epic] = rep
                    disponible -= taille * marge_unite
                    noter(texte + f" : ORDRE PASSÉ, taille {taille}, risque {risque} €, "
                                  f"objectif +{round(risque * c['objectif_r'], 2)} €.")
                else:
                    noter(texte + f" : ordre refusé ({rep.get('reason') or rep.get('rejectReason') or statut}).")
            except Exception as e:
                noter(texte + f" : erreur ({str(e)[:150]})")

        # --- Trades fermés : vrais gains et pertes encaissés ---
        try:
            depuis = etat["depart"]["date"][:19]
            trs = api.transactions(depuis, maintenant().strftime("%Y-%m-%dT%H:%M:%S"))
            etat["fermes"] = [{"date": t.get("dateUtc") or t.get("date"), "marche": t.get("instrumentName"),
                               "type": t.get("transactionType"), "euros": float(t.get("size") or 0)}
                              for t in trs if t.get("transactionType") in ("TRADE", "SWAP", "TRADE_COMMISSION",
                                                                          "GUARANTEED_STOP_LOSS_COMMISSION")]
        except Exception as e:
            print(f"Historique indisponible ({str(e)[:100]})")
    finally:
        api.deconnexion()
    del ordres[300:]
    etat["recrues"] = len(recrues)
    etat["depots"] = R.DEPOTS
    etat["maj"] = maintenant().strftime("%Y-%m-%dT%H:%M:%SZ")
    ETAT.parent.mkdir(parents=True, exist_ok=True)
    ETAT.write_text(json.dumps(etat, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    tour()
