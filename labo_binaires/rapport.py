"""Fabrique labo_binaires/RAPPORT.md depuis resultats.json.
Pour chaque stratégie et marché : la variante choisie sur 2020-2022 SEULEMENT (meilleure réussite, >= 300 trades),
puis jugée telle quelle sur 2023-2026. Usage : python labo_binaires/rapport.py"""
import json
from pathlib import Path

ICI = Path(__file__).parent
R = json.loads((ICI / "resultats.json").read_text())
NOMS = {"S1": "Triple confirmation (div. RSI + volatilité + bougie)", "S2": "Keltner + RSI, 13-17 h UTC",
        "S3": "Fibonacci à l'ouverture Londres / New York", "S4": "Pic de volume + déséquilibre (« 100 % »)",
        "S5": "IQ Option RSI + Centre de gravité", "S6": "IQ Option Canaux calmes (ADX + RSI)",
        "S7": "IQ Option Vortex + TSI", "S8": "Pocket Option Bollinger + RSI 1 min",
        "S9": "Quotex MM5/MM20 + RSI + avalement", "S10": "« Stratégie 90 % » MM20 + RSI + avalement"}


def ev(p, paiement):  # gain moyen par mise de 1 € en option binaire
    return p / 100 * paiement - (1 - p / 100)


def verdict(oos, ret, mel):
    if mel["reussite"] is not None and mel["n"] >= 300 and mel["reussite"] > 53:
        return "jeté (prix mélangés > 53 %)"
    p = oos["reussite"] or 0
    if p >= 55.6 and (ret["reussite"] or 0) >= 55.6:
        return "au-dessus du seuil à 80 %"
    if p >= 54.05 and (ret["reussite"] or 0) >= 54.05:
        return "juste au-dessus du seuil à 85 %"
    if p > 52:
        return "vrai petit avantage, sous le seuil binaire"
    return "rien"


lignes, meilleurs = [], []
for marche, v in R.items():
    for fam in NOMS:
        cand = [(k, x) for k, x in v["vrai"].items() if k.split()[0] == fam and x["2020-22"]["n"] >= 300]
        if not cand:
            continue
        k, x = max(cand, key=lambda kx: kx[1]["2020-22"]["reussite"] or 0)
        oos, ret, mel = x["2023-26"], v["retard1"][k]["2023-26"], v["melange"][k]["tout"]
        lignes.append((marche, fam, k, x["2020-22"], oos, ret, mel, verdict(oos, ret, mel)))
    for k, x in v["vrai"].items():
        meilleurs.append((x["2023-26"]["reussite"] or 0, marche, k, x["2023-26"]["n"]))

L = ["# Labo « options binaires 90-100 % » (13/12/2026)", "",
     "**Verdict : aucune stratégie n'approche 90 %. Le maximum mesuré hors échantillon est ~58 %.** Les articles ne",
     "donnent aucun chiffre vérifiable (Traders Union : aucun réglage ; les autres : réglages partiels, 0 backtest).",
     "Une seule piste dépasse le seuil de rentabilité d'une option binaire de façon stable : « Canaux calmes » sur",
     "BTC/ETH en 5 min (voir plus bas). En CFD avec frais réels : 0 stratégie positive.", "",
     "Données : bougies 1 min Binance janv. 2020 -> nov. 2026 (EUR/USD = paire EURUSDT de Binance, BTC, ETH).",
     "Réglage choisi sur 2020-2022 SEULEMENT, puis jugé tel quel sur 2023-2026 (jamais vu).",
     "Seuil de rentabilité d'une option binaire : 55,6 % de réussite si le paiement est de 80 %, 54,1 % à 85 %.",
     "« Gain binaire » = gain moyen par mise de 1 € avec un paiement de 85 %. « CFD net » = mouvement moyen moins le",
     "spread Capital.com approximatif (EURUSD 0,6 pb, BTC 6 pb, ETH 10 pb ; 1 pb = 0,01 %).", "",
     "| Marché | Stratégie | Variante choisie (2020-22) | Réussite 2020-22 | Réussite 2023-26 (trades) | Entrée 1 min en retard | "
     "Prix mélangés | Gain binaire 85 % | CFD net pb | Verdict |",
     "|---|---|---|---|---|---|---|---|---|---|"]
for marche, fam, k, a, oos, ret, mel, vd in lignes:
    L.append(f"| {marche} | {NOMS[fam]} | {k} | {a['reussite']} % | **{oos['reussite']} %** ({oos['n']}) | "
             f"{ret['reussite']} % | {mel['reussite']} % | {ev(oos['reussite'] or 0, 0.85):+.3f} € | {oos['cfd_net_pb']} | {vd} |")
meilleurs.sort(reverse=True)
L += ["", "## Les 10 meilleures réussites 2023-2026, toutes variantes confondues (choisies APRÈS coup, donc optimistes)", "",
      "| Réussite | Marché | Variante | Trades |", "|---|---|---|---|"]
L += [f"| {p} % | {m} | {k} | {n} |" for p, m, k, n in meilleurs[:10]]
L += ["", "## Seule piste qui tient : IQ Option « Canaux calmes » en bougies 5 min sur BTC et ETH", "",
      "Règle : ADX 20 sous 30 (marché calme) ; le RSI 14 passe sous 30 -> CALL, passe au-dessus de 70 -> PUT ; expiration 15 min.",
      "Réussite par année (calculée à part le 13/12, même code) :", "",
      "| Marché | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Mois gagnants (paiement 85 %) | Trades/mois |",
      "|---|---|---|---|---|---|---|---|---|---|",
      "| BTC | 60,0 | 55,6 | 57,3 | 60,1 | 56,1 | 56,1 | 58,8 | 77 % | ~147 |",
      "| ETH | 56,5 | 54,8 | 57,7 | 59,7 | 57,8 | 57,8 | 58,3 | 78 % | ~151 |", "",
      "Tient avec 1 min de retard à l'entrée, retombe à 50 % sur prix mélangés. MAIS le mouvement moyen est minuscule :",
      "en CFD chez Capital.com le spread mange tout (-5 à -10 pb par trade). L'avantage n'existe donc QUE si on est payé",
      "en tout-ou-rien (option binaire) avec un paiement >= 85 %, sur un flux de prix proche de Binance. Les options",
      "binaires sont interdites aux particuliers dans l'UE : à suivre en papier seulement.", ""]
(ICI / "RAPPORT.md").write_text("\n".join(L) + "\n")
print("\n".join(L))
