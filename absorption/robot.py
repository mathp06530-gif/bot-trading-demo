"""Robot « Absorption 4 h » : test DIRECT SANS ORDRES (papier), bitcoin.

Piste trouvée au labo footprint (labo_footprint/RESULTATS.md, 13/12/2026) :
  delta = 2 x volume acheteur agressif - volume total (bougies 1 min BTCUSDT Binance)
  imbalance 4 h = somme(delta, 240 min) / somme(volume, 240 min)
  absorption = z(imbalance 4 h) - z(rendement 4 h), z calculé sur les 7 jours passés
  >= +5 : acheteurs agressifs mais le prix ne monte pas  -> ACHAT fictif
  <= -5 : vendeurs agressifs mais le prix ne baisse pas  -> VENTE fictive
  sortie 240 min plus tard, 1 position à la fois, frais 0,10 % aller-retour (futures taker).
Backtest : 2017-21 (choix) 98 trades, 65 %, +0,73 %/trade ; 2022-26 (jamais vu) 60 trades, 58 %, +0,52 %/trade.
Environ 1 trade par mois : il faudra plusieurs mois pour juger. AUCUN ordre n'est envoyé nulle part.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import requests

API = "https://data-api.binance.vision/api/v3/klines"   # données publiques Binance (sans clé)
FICHIER = Path(__file__).resolve().parent.parent / "docs" / "absorption" / "etat.json"
K = 240            # fenêtre du delta / du rendement (minutes)
H = 240            # durée du trade (minutes)
SEUIL = 5.0
FENETRE_Z = 10080  # 7 jours
FRAIS = 0.0010
CAPITAL_DEPART = 100.0
RETARD_MAX_MIN = 3  # signal plus vieux que ça (robot en retard) = noté « manqué », pas d'entrée au mauvais prix


def bougies(n=FENETRE_Z + K + 120):
    """Dernières bougies 1 min FERMÉES."""
    fin = None
    morceaux = []
    while sum(len(m) for m in morceaux) < n:
        p = {"symbol": "BTCUSDT", "interval": "1m", "limit": 1000}
        if fin:
            p["endTime"] = fin
        r = requests.get(API, params=p, timeout=20)
        r.raise_for_status()
        x = r.json()
        if not x:
            break
        morceaux.insert(0, x)
        fin = x[0][0] - 1
    d = pd.DataFrame([b for m in morceaux for b in m]).iloc[:, [0, 4, 5, 9]]
    d.columns = ["t", "c", "v", "tb"]
    d = d.astype(float).drop_duplicates("t").sort_values("t").reset_index(drop=True)
    maintenant = datetime.now(timezone.utc).timestamp() * 1000
    return d[d.t + 60_000 <= maintenant].reset_index(drop=True)  # on enlève la bougie en cours


def absorption(d):
    lc = np.log(d.c.values)
    v = d.v.values
    delta = 2 * d.tb.values - v
    imb = pd.Series(delta).rolling(K).sum() / pd.Series(v).rolling(K).sum().clip(lower=1e-9)
    ret = pd.Series(lc).diff(K)
    z = lambda s: (s - s.rolling(FENETRE_Z, min_periods=2000).mean()) / s.rolling(FENETRE_Z, min_periods=2000).std()
    return (z(imb) - z(ret)).values


def iso(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def tour():
    etat = json.loads(FICHIER.read_text()) if FICHIER.exists() else {}
    etat.setdefault("capital", CAPITAL_DEPART)
    etat.setdefault("fermes", [])
    etat.setdefault("journal", [])
    etat.setdefault("dernier_signal_vu", 0)
    d = bougies()
    f = absorption(d)
    t, c = d.t.values, d.c.values
    dernier = len(d) - 1
    pos = etat.get("position")

    # 1) Sortie après 240 min, au prix de clôture de la minute prévue
    if pos:
        fin = pos["entree_ms"] + H * 60_000
        idx = np.flatnonzero(t >= fin)
        if len(idx):
            i = idx[0]
            brut = pos["sens"] * (c[i] / pos["prix_entree"] - 1)
            net = brut - FRAIS
            euros = etat["capital"] * net
            etat["capital"] = round(etat["capital"] + euros, 4)
            etat["fermes"].insert(0, {**pos, "sortie_ms": int(t[i]), "sortie": iso(t[i]), "prix_sortie": float(c[i]),
                                      "brut_pct": round(brut * 100, 3), "net_pct": round(net * 100, 3), "euros": round(euros, 2)})
            etat["journal"].insert(0, f"{iso(t[i])} : sortie {'achat' if pos['sens'] == 1 else 'vente'} à {c[i]:.0f} $, "
                                      f"{net * 100:+.2f} % après frais ({euros:+.2f} €)")
            pos = etat["position"] = None

    # 2) Nouveaux signaux depuis le dernier tour
    for i in np.flatnonzero(t > etat["dernier_signal_vu"]):
        if np.isnan(f[i]) or abs(f[i]) < SEUIL:
            continue
        sens = 1 if f[i] > 0 else -1
        if pos:  # 1 position à la fois (comme le backtest)
            continue
        retard = (t[dernier] - t[i]) / 60_000
        if retard > RETARD_MAX_MIN:
            etat["journal"].insert(0, f"{iso(t[i])} : signal {f[i]:+.1f} MANQUÉ (robot en retard de {retard:.0f} min)")
            continue
        pos = etat["position"] = {"sens": sens, "signal": round(float(f[i]), 2), "signal_ms": int(t[i]),
                                  "entree_ms": int(t[dernier]), "entree": iso(t[dernier]), "prix_entree": float(c[dernier])}
        etat["journal"].insert(0, f"{iso(t[dernier])} : {'ACHAT' if sens == 1 else 'VENTE'} fictif à {c[dernier]:.0f} $ "
                                  f"(absorption {f[i]:+.1f}, sortie dans 4 h)")
    etat["dernier_signal_vu"] = int(t[dernier])

    if pos:
        brut = pos["sens"] * (c[dernier] / pos["prix_entree"] - 1)
        pos["latent_pct"] = round((brut - FRAIS) * 100, 3)
        pos["sortie_prevue"] = iso(pos["entree_ms"] + H * 60_000)
    fe = etat["fermes"]
    etat.update({
        "maj": iso(t[dernier] + 60_000), "prix": float(c[dernier]), "jauge": round(float(f[dernier]), 2), "seuil": SEUIL,
        "jauge_24h": [round(float(x), 2) for x in f[-1440::15]],
        "trades": len(fe), "gagnants": sum(1 for x in fe if x["net_pct"] > 0),
        "moyenne_pct": round(sum(x["net_pct"] for x in fe) / len(fe), 3) if fe else None,
        "backtest": {"periode_choix": "2017-2021 : 98 trades, 65 %, +0,73 %/trade",
                     "periode_jamais_vue": "2022-2026 : 60 trades, 58 %, +0,52 %/trade"},
    })
    etat["journal"] = etat["journal"][:200]
    FICHIER.write_text(json.dumps(etat, ensure_ascii=False, indent=1))
    print(f"{etat['maj']} prix {etat['prix']:.0f} jauge {etat['jauge']:+.2f} position {bool(pos)}")


if __name__ == "__main__":
    tour()
