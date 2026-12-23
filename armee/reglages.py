"""Réglages de l'armée de bots. Tout est modifiable ici, ou par une variable d'environnement du même nom."""
import os


def _env(nom, defaut):
    v = os.getenv(nom)
    if v is None or v.strip() == "":
        return defaut
    return type(defaut)(v) if not isinstance(defaut, list) else [x.strip() for x in v.split(",") if x.strip()]


# Marchés surveillés (codes Capital.com). Un marché inconnu est simplement ignoré.
MARCHES = _env("MARCHES", ["GOLD", "SILVER", "OIL_CRUDE", "NATURALGAS", "US100", "US500", "US30", "DE40",
                           "EURUSD", "GBPUSD", "BTCUSD", "ETHUSD"])
# Unités de temps des graphiques analysés : bougies de 15 min et de 1 h.
UNITES = _env("UNITES", ["MINUTE_15", "HOUR"])
MINUTES = {"MINUTE_5": 5, "MINUTE_15": 15, "HOUR": 60, "HOUR_4": 240}
JOURS_HISTORIQUE = {"MINUTE_5": 120, "MINUTE_15": 400, "HOUR": 730, "HOUR_4": 1500}

# Règle de Mathis : 5 € maximum perdus par trade, levier x10.
RISQUE_EUR = _env("RISQUE_EUR", 5.0)
LEVIER = _env("LEVIER", 10)
# Stop-loss = 1,5 fois le mouvement moyen d'une bougie (ATR 14). Objectif (TP) = 1 à 3 fois le stop,
# choisi par l'entraînement pour chaque soldat et chaque marché.
STOP_ATR = _env("STOP_ATR", 1.5)
OBJECTIFS_R = [1.0, 1.5, 2.0, 3.0]
# Pas plus de 5 positions en même temps (au-delà, la marge d'un compte de ~90 € ne suffit plus),
# une seule position par marché.
POSITIONS_MAX = _env("POSITIONS_MAX", 5)

# Entraînement : une recrue (soldat x marché x unité) n'est envoyée au combat que si elle gagne
# APRÈS frais sur la période d'entraînement ET sur la période de contrôle (jamais vue pendant le choix).
PART_ENTRAINEMENT = 0.7
GAIN_MIN_R = _env("GAIN_MIN_R", 0.05)   # gain moyen minimum par trade, en multiples du risque
TRADES_MIN_ENTRAINEMENT = 20
TRADES_MIN_CONTROLE = 10

# Début du test de 7 jours (heure de Paris le 02/12/2026).
DEBUT_TEST = "2026-12-02"
FIN_TEST = "2026-12-09"

# Argent ajouté ou retiré à la main sur le compte démo : ce n'est PAS un gain ni une perte de l'armée.
# La page de suivi le retire du résultat. Ajouter une ligne à chaque nouveau dépôt.
DEPOTS = [
    {"date": "2026-12-02T13:45Z", "euros": 9.47, "note": "Compte démo remis à 100 € par Mathis"},
    # Le 5/12 vers 21 h 15 (Paris), le compte démo a été remis à 1 000 € : il valait 83,39 € (positions comprises).
    {"date": "2026-12-05T20:15Z", "euros": 916.61, "note": "Compte démo remis à 1 000 €"},
]

# Sorties (labo armee/sorties.py, 04/12/2026) : plus d'objectif fixe, un stop suiveur protège les gains.
# Dès que le trade a gagné +2 fois le risque, le stop suit le meilleur prix à 2 fois le risque de distance
# (il ne fait que monter). Testé sur l'historique : mieux que l'objectif fixe sur l'entraînement ET le contrôle.
# Pour revenir à l'ancienne règle : SANS_OBJECTIF="non" et SUIVEUR_APRES_R=0.
SANS_OBJECTIF = _env("SANS_OBJECTIF", "oui")
SUIVEUR_APRES_R = _env("SUIVEUR_APRES_R", 2.0)
SUIVEUR_DISTANCE_R = _env("SUIVEUR_DISTANCE_R", 2.0)
