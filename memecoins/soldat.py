"""Soldat memecoins : trading FICTIF (aucun argent réel, aucun portefeuille branché).

Il lit les prix publics et gratuits de GeckoTerminal (mêmes pools que sur DexScreener / MoonX, réseau Solana) :
  1. liste des pools memecoins tendance sur Solana ;
  2. filtres anti-arnaque : liquidité >= 100 000 $, volume 24 h >= 500 000 $, pool créé il y a plus de 24 h ;
  3. signal sur bougies 5 min FERMÉES : EMA 9 croise au-dessus de l'EMA 21, prix au-dessus de l'EMA 50,
     volume de la bougie > 1,5 fois la moyenne ;
  4. achat fictif avec stop à 1,5 ATR et objectif à 2 fois le stop. Taille calculée pour perdre 5 € au stop
     (sans levier : un memecoin s'achète au comptant, mise max 100 €) ;
  5. frais comptés : 1 % aller-retour (frais de la plateforme + glissement de prix).
Si le prix saute par-dessus le stop (fréquent sur les memecoins), la perte est comptée au VRAI prix, donc
elle peut dépasser 5 €. Résultats dans docs/armee/memecoins.json.
"""
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

API = "https://api.geckoterminal.com/api/v2/networks/solana"
FICHIER = Path(__file__).resolve().parent.parent / "docs" / "armee" / "memecoins.json"
CAPITAL_DEPART = 100.0
RISQUE_EUR = 5.0
MISE_MAX = 100.0
STOP_ATR = 1.5
OBJECTIF_R = 2.0
FRAIS = 0.01
POSITIONS_MAX = 3
LIQUIDITE_MIN = 100_000
VOLUME_MIN = 500_000
AGE_MIN_H = 24
# Monnaies « non meme » à ignorer (stablecoins, SOL, grosses cryptos)
EXCLUS = {"SOL", "WSOL", "USDC", "USDT", "JUP", "JTO", "RAY", "PYTH", "BTC", "ETH", "WETH", "WBTC", "CBBTC", "JITOSOL", "MSOL"}

# --- SECTION RÉEL (MoonX) ----------------------------------------------------------------------------
# Double verrou : aucun ordre réel tant que MOONX_REEL ne vaut pas "oui" ET que les outils d'ordre MoonX
# ne sont pas branchés (MOONX_OUTIL_ACHAT / MOONX_OUTIL_VENTE). Décision de Mathis prévue le 9/12/2026.
REEL = os.getenv("MOONX_REEL", "non").strip().lower() == "oui"
MISE_REELLE_EUR = float(os.getenv("MOONX_MISE_EUR", "5") or 5)   # montant réel par trade quand ce sera activé
OUTIL_ACHAT = os.getenv("MOONX_OUTIL_ACHAT", "").strip()
OUTIL_VENTE = os.getenv("MOONX_OUTIL_VENTE", "").strip()


def statut_reel():
    branche = bool(os.getenv("MOONX_MCP_TOKEN", "").strip())
    outils = bool(OUTIL_ACHAT and OUTIL_VENTE)
    if REEL and branche and outils:
        msg = f"ACTIF : chaque achat fictif est aussi passé en réel sur MoonX ({MISE_REELLE_EUR:.0f} € par trade)."
    elif not branche:
        msg = "Désactivé. MoonX pas encore branché (secret MOONX_MCP_TOKEN à ajouter)."
    elif not outils:
        msg = "Désactivé. MoonX branché, ordres pas encore câblés (en attente de la liste des outils MoonX)."
    else:
        msg = "Désactivé (interrupteur sur « non »). Prêt à être allumé après la décision du 9/12."
    return {"actif": REEL and branche and outils, "branche": branche, "ordres_cables": outils,
            "mise_eur": MISE_REELLE_EUR, "message": msg}


def ordre_reel(sens, position, noter):
    """Passe l'ordre réel sur MoonX. Ne fait RIEN si la section réel est désactivée."""
    st = statut_reel()
    if not st["actif"]:
        return None
    from memecoins.moonx import MoonX, ErreurMoonX
    try:
        mx = MoonX()
        mx.connexion()
        outil = OUTIL_ACHAT if sens == "achat" else OUTIL_VENTE
        gabarit = os.getenv("MOONX_ARGS_ACHAT" if sens == "achat" else "MOONX_ARGS_VENTE", "{}")
        args = json.loads(gabarit.replace("{jeton}", position.get("jeton", "")).replace("{pool}", position["pool"])
                          .replace("{montant}", str(MISE_REELLE_EUR)))
        rep = mx.appeler(outil, args)
        noter(f"RÉEL MoonX : {sens} {position['nom']} envoyé.")
        return rep
    except (ErreurMoonX, ValueError) as e:
        noter(f"RÉEL MoonX : {sens} {position['nom']} en erreur ({str(e)[:150]}).")
        return {"erreur": str(e)[:200]}


http = requests.Session()
http.headers.update({"Accept": "application/json;version=20230302", "User-Agent": "bot-trading-demo"})


def maintenant():
    return datetime.now(timezone.utc)


def lire_api(chemin, params=None):
    for essai in range(3):
        r = http.get(API + chemin, params=params, timeout=20)
        if r.status_code == 429:
            time.sleep(10 * (essai + 1))
            continue
        r.raise_for_status()
        return r.json()
    r.raise_for_status()


def bougies(pool):
    d = lire_api(f"/pools/{pool}/ohlcv/minute", {"aggregate": 5, "limit": 120, "currency": "usd"})
    liste = d["data"]["attributes"]["ohlcv_list"]
    df = pd.DataFrame(liste, columns=["t", "o", "h", "l", "c", "v"]).sort_values("t").reset_index(drop=True)
    # la dernière bougie est encore en cours
    if len(df) and df["t"].iloc[-1] + 300 > time.time():
        df = df.iloc[:-1]
    return df


def signal(df):
    if len(df) < 60:
        return False, 0.0
    c = df["c"]
    e9, e21, e50 = (c.ewm(span=n, adjust=False).mean() for n in (9, 21, 50))
    pc = c.shift(1)
    tr = pd.concat([df["h"] - df["l"], (df["h"] - pc).abs(), (df["l"] - pc).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / 14, adjust=False).mean()
    croise = e9.iloc[-1] > e21.iloc[-1] and e9.iloc[-2] <= e21.iloc[-2]
    ok = croise and c.iloc[-1] > e50.iloc[-1] and df["v"].iloc[-1] > 1.5 * df["v"].iloc[-21:-1].mean()
    return bool(ok), float(atr.iloc[-1])


def tour():
    etat = json.loads(FICHIER.read_text()) if FICHIER.exists() else {}
    etat.setdefault("depart", {"date": maintenant().strftime("%Y-%m-%dT%H:%M:%SZ"), "capital": CAPITAL_DEPART})
    ouverts = etat.setdefault("positions", [])
    fermes = etat.setdefault("fermes", [])
    journal = etat.setdefault("journal", [])
    vus = etat.setdefault("derniere_bougie", {})

    def noter(msg):
        journal.insert(0, {"date": maintenant().strftime("%Y-%m-%dT%H:%MZ"), "message": msg})
        del journal[150:]
        print(msg)

    # 1. Suivre les positions ouvertes (prix du moment)
    if ouverts:
        adresses = ",".join(p["pool"] for p in ouverts)
        prix = {p["attributes"]["address"]: float(p["attributes"]["base_token_price_usd"])
                for p in lire_api(f"/pools/multi/{adresses}")["data"]}
        for p in list(ouverts):
            px = prix.get(p["pool"])
            if px is None:
                continue
            p["prix_actuel"] = px
            p["latent"] = round(p["mise"] * (px / p["prix_entree"] - 1), 2)
            sortie = None
            if px <= p["stop"]:
                sortie = "stop"
            elif px >= p["objectif"]:
                sortie = "objectif"
            if sortie:
                euros = round(p["mise"] * (px / p["prix_entree"] - 1) - p["mise"] * FRAIS, 2)
                fermes.insert(0, {**p, "sortie": sortie, "prix_sortie": px, "euros": euros,
                                  "ferme_le": maintenant().strftime("%Y-%m-%dT%H:%MZ")})
                ouverts.remove(p)
                if p.get("reel"):
                    fermes[0]["reel_sortie"] = ordre_reel("vente", p, noter)
                noter(f"{p['nom']} : {'OBJECTIF atteint' if sortie == 'objectif' else 'stop touché'}, {euros:+.2f} €.")

    # 2. Chercher de nouvelles occasions
    if len(ouverts) < POSITIONS_MAX:
        tendance = lire_api("/trending_pools", {"duration": "1h", "page": 1})["data"]
        candidats = []
        for p in tendance:
            a = p["attributes"]
            nom = a.get("name", "?")
            base = nom.split("/")[0].strip().upper()
            if base in EXCLUS or any(o["pool"] == a["address"] for o in ouverts):
                continue
            try:
                age_h = (maintenant() - datetime.fromisoformat(a["pool_created_at"].replace("Z", "+00:00"))).total_seconds() / 3600
                liq = float(a.get("reserve_in_usd") or 0)
                vol = float((a.get("volume_usd") or {}).get("h24") or 0)
            except Exception:
                continue
            if liq >= LIQUIDITE_MIN and vol >= VOLUME_MIN and age_h >= AGE_MIN_H:
                base_id = (((p.get("relationships") or {}).get("base_token") or {}).get("data") or {}).get("id", "")
                candidats.append((vol, a["address"], nom, base_id.replace("solana_", "")))
        candidats.sort(reverse=True)
        for vol, pool, nom, jeton in candidats[:12]:
            if len(ouverts) >= POSITIONS_MAX:
                break
            try:
                df = bougies(pool)
            except Exception as e:
                print(f"{nom} : bougies indisponibles ({str(e)[:80]})")
                continue
            time.sleep(2.5)    # GeckoTerminal : 30 appels par minute au maximum
            if df.empty:
                continue
            t = str(int(df["t"].iloc[-1]))
            if vus.get(pool) == t:
                continue
            vus[pool] = t
            ok, atr = signal(df)
            if not ok or atr <= 0:
                continue
            entree = float(df["c"].iloc[-1])
            dist = STOP_ATR * atr
            stop_pct = dist / entree
            mise = round(min(MISE_MAX, RISQUE_EUR / (stop_pct + FRAIS)), 2)
            ouverts.append({"pool": pool, "nom": nom, "ouvert_le": maintenant().strftime("%Y-%m-%dT%H:%MZ"),
                            "prix_entree": entree, "stop": entree - dist, "objectif": entree + OBJECTIF_R * dist,
                            "jeton": jeton, "mise": mise, "stop_pct": round(stop_pct * 100, 2), "latent": 0.0,
                            "lien": f"https://www.geckoterminal.com/solana/pools/{pool}"})
            ouverts[-1]["reel"] = ordre_reel("achat", ouverts[-1], noter)
            noter(f"ACHAT FICTIF {nom} : mise {mise} €, stop -{stop_pct * 100:.1f} %, objectif +{OBJECTIF_R * stop_pct * 100:.1f} %.")
        # oublier les pools trop anciens dans la mémoire des bougies
        if len(vus) > 300:
            for k in list(vus)[:-300]:
                del vus[k]

    encaisse = sum(f["euros"] for f in fermes)
    latent = sum(p.get("latent", 0) for p in ouverts)
    etat["capital"] = round(CAPITAL_DEPART + encaisse, 2)
    etat["encaisse"] = round(encaisse, 2)
    etat["latent"] = round(latent, 2)
    etat["gagnants"] = sum(1 for f in fermes if f["euros"] > 0)
    etat["reel"] = statut_reel()
    etat["maj"] = maintenant().strftime("%Y-%m-%dT%H:%M:%SZ")
    del fermes[300:]
    FICHIER.parent.mkdir(parents=True, exist_ok=True)
    FICHIER.write_text(json.dumps(etat, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    tour()
