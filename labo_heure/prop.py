"""LABO « COMPTE FINANCÉ 10 k » (2/12/2026, idée de Mathis : payer un challenge, trader un compte de 10 000 $ et garder
80 % des gains). Aucun ordre.

Règles typiques d'un challenge 1 étape à 10 k (FundedFX, 2026) : prix 85 $, objectif +8 % en 30 jours max, perte max
4 % par jour, perte max 8 % au total (fixe). Compte financé : mêmes limites, paiement toutes les 2 semaines si
+100 $ au moins, 80 % pour le trader, puis le compte repart de 10 000 $. On joue au plus 90 jours financés.
Chaque départ tous les 3 jours depuis 2021, sur les vrais trades des méthodes (frais MoonX au marché).

Usage : python labo_heure/prop.py <dossier_binance> <rapport.md> <resultats.json>
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from crypto import bougies  # noqa: E402
from doubler import FRAIS, atr, en15, hasard, rejouer, silver_bullet, supertrend  # noqa: E402

PRIX, CAP, OBJ, PERTE_JOUR, PERTE_MAX, PART = 85.0, 10000.0, 0.08, 0.04, 0.08, 0.80
JOURS_CHALLENGE, JOURS_FINANCE, PAIEMENT_JOURS, PAIEMENT_MIN = 30, 90, 14, 100.0


def gros_pari(d):
    """Un trade par jour à 0 h UTC, sens au hasard, stop 2 %, objectif 4 % (2R) : peu de trades, frais faibles."""
    rng = np.random.default_rng(5)
    out = []
    for i in np.where((d.index.hour == 0) & (d.index.minute == 0))[0]:
        s = 1 if rng.random() < 0.5 else -1
        e = d.open.iloc[i]
        out.append((i, s, e * (1 - 0.02 * s), e * (1 + 0.04 * s), i + 287))
    return out


def jouer(tr, debut, jours, risque, regle_paiement):
    """Rejoue les trades à partir de `debut`. Renvoie (statut, gains payés, fin). statut : réussi / raté / temps."""
    t = tr.t
    a, b = t.searchsorted(debut), t.searchsorted(debut + pd.Timedelta(days=jours))
    eq, jour, depart_jour, paye = CAP, None, CAP, 0.0
    dernier_paiement = debut
    for k in range(a, b):
        tk = t.iloc[k]
        if tk.date() != jour:
            jour, depart_jour = tk.date(), eq
        notion = risque * CAP / tr.risque.iloc[k]
        pire = eq - notion * tr.pire.iloc[k]
        if pire < depart_jour * (1 - PERTE_JOUR) or pire < CAP * (1 - PERTE_MAX):
            return "raté", paye, tk
        eq += notion * tr.net.iloc[k]
        if eq < depart_jour * (1 - PERTE_JOUR) or eq < CAP * (1 - PERTE_MAX):
            return "raté", paye, tk
        if not regle_paiement and eq >= CAP * (1 + OBJ):
            return "réussi", 0.0, tk
        if regle_paiement and tk - dernier_paiement >= pd.Timedelta(days=PAIEMENT_JOURS) and eq - CAP >= PAIEMENT_MIN:
            paye += PART * (eq - CAP)
            eq, dernier_paiement = CAP, tk
    return "temps", paye, debut + pd.Timedelta(days=jours)


def simuler(tr, risque):
    tr = tr.sort_values("t").reset_index(drop=True)
    debuts = pd.date_range(pd.Timestamp("2021-01-01", tz="UTC"), tr.t.max() - pd.Timedelta(days=JOURS_CHALLENGE + JOURS_FINANCE), freq="3D")
    reussi, paiements, au_moins_un = 0, [], 0
    for d0 in debuts:
        st, _, fin = jouer(tr, d0, JOURS_CHALLENGE, risque, False)
        if st != "réussi":
            paiements.append(0.0)
            continue
        reussi += 1
        _, paye, _ = jouer(tr, fin, JOURS_FINANCE, risque, True)
        paiements.append(paye)
        au_moins_un += paye > 0
    p = np.array(paiements)
    n = len(p)
    p_paye = au_moins_un / n if n else 0
    return {"departs": n, "reussite_challenge_pct": round(100 * reussi / n, 1), "au_moins_un_paiement_pct": round(100 * p_paye, 1),
            "gain_moyen_par_essai": round(p.mean() - PRIX, 1), "paiement_moyen_si_paye": round(p[p > 0].mean(), 0) if (p > 0).any() else 0,
            "essais_moyens_avant_paiement": round(1 / p_paye, 1) if p_paye else None,
            "cout_moyen_avant_paiement": round(PRIX / p_paye, 0) if p_paye else None}


def principal():
    dossier, rapport, sortie = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    res = []
    for s in ["BTCUSDT", "ETHUSDT", "SOLUSDT"]:
        d = bougies(dossier, s)
        if d is None:
            continue
        d = d[d.index >= pd.Timestamp("2020-06-01", tz="UTC")]
        d15 = en15(d)
        for nom, base, sig in [("Supertrend 10/3 15 min (meilleure méthode d'influenceur)", d15, supertrend(d15)),
                               ("Silver Bullet ICT", d, silver_bullet(d)),
                               ("Gros pari quotidien au hasard (stop 2 %, objectif 4 %)", d, gros_pari(d)),
                               ("Pile ou face 5 min (stop 1 ATR, 2R)", d, hasard(d))]:
            tr = rejouer(base, sig, FRAIS)
            for risque in (0.005, 0.01, 0.02, 0.035):
                r = simuler(tr, risque)
                r.update({"methode": nom, "marche": s, "risque_par_trade_pct": round(risque * 100, 1)})
                res.append(r)
                print(r, flush=True)
    sortie.write_text(json.dumps(res, indent=1, ensure_ascii=False))
    L = ["# Labo « compte financé 10 k » (challenge type 1 étape, 85 $)", "",
         f"Règles simulées : objectif +{OBJ*100:.0f} % en {JOURS_CHALLENGE} j, perte max {PERTE_JOUR*100:.0f} %/jour et {PERTE_MAX*100:.0f} % au total ; "
         f"financé : paiement toutes les {PAIEMENT_JOURS} j (min {PAIEMENT_MIN:.0f} $), {PART*100:.0f} % pour toi, {JOURS_FINANCE} j joués. Frais MoonX au marché.", "",
         "| Méthode | Marché | Risque / trade | Challenge réussi | Au moins 1 paiement | Paiement moyen si payé | Essais avant 1 paiement | Coût moyen avant 1 paiement | Gain moyen par essai (après 85 $) |",
         "|---|---|---|---|---|---|---|---|---|"]
    for r in res:
        L.append(f"| {r['methode']} | {r['marche']} | {r['risque_par_trade_pct']} % | {r['reussite_challenge_pct']} % | **{r['au_moins_un_paiement_pct']} %** | "
                 f"{r['paiement_moyen_si_paye']} $ | {r['essais_moyens_avant_paiement']} | {r['cout_moyen_avant_paiement']} $ | **{r['gain_moyen_par_essai']} $** |")
    rapport.write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    principal()
