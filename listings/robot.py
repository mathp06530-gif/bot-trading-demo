"""Robot « Nouveaux listings Binance » : test DIRECT SANS ORDRES (papier), 300 € fictifs.

Deux pistes du labo x2 (labo_x2/RESULTATS.md, 13/12/2026) :
  A) ANNONCE : dès que Binance publie « Binance Will List X (TOK) », achat FICTIF de TOK sur OKX / Gate / KuCoin
     si l'annonce a moins de 5 min ; revente fictive 60 min plus tard. 100 € par trade, 1 % de frais + glissement.
     Backtest 2020-26 (50 annonces, entrée +5 min, sortie +60 min) : médiane +2,9 %, 62 % gagnants, pareil 2023-26.
     Après 10 min de retard l'avance disparaît : un signal vu trop tard est noté « manqué ».
  B) VENTE DU NOUVEAU LISTING : 1 jour après l'ouverture du marché TOKUSDT sur Binance, vente FICTIVE tenue 30 jours,
     stop si le prix double (perte = mise). 100 € par trade, 3 au maximum, 0,2 % de frais + 0,04 %/jour de financement.
     Backtest 68 listings 2020-26 : +6,9 %/trade, 71 % gagnants ; 2023-26 jamais vu : +5,6 %/trade.
  C) OUVERTURE COINBASE (labo_scalping, 14/12/2026) : dès qu'une nouvelle paire -USD fait sa 1re cotation sur
     Coinbase (vue dans les 3 min), achat FICTIF du contrat perpétuel de la crypto (prix OKX swap, sinon Binance),
     revente 15 min après ou stop -5 %. 100 € par trade, frais 0,055 % x 2 + 0,1 % de glissement par côté.
     Backtest 170 ouvertures 2021-26 (entrée 1 min après) : +0,4 %/trade en 2021-23, +1,0 % en 2024-26 ;
     témoin (même heure 7 jours avant) -0,2 %. Piste à CONFIRMER en papier.
AUCUN ordre n'est envoyé nulle part, aucune clé.
"""
import json, re, time
from datetime import datetime, timezone
from pathlib import Path

import requests

FICHIER = Path(__file__).resolve().parent.parent / "docs" / "listings" / "etat.json"
ANNONCES = "https://www.binance.com/bapi/composite/v1/public/cms/article/list/query?type=1&catalogId=48&pageNo=1&pageSize=10"
BINANCE = "https://data-api.binance.vision/api/v3"
UA = {"User-Agent": "Mozilla/5.0"}
CAPITAL = 300.0
MISE_A, FRAIS_A, DUREE_A_MIN, RETARD_MAX_A = 100.0, 0.01, 60, 5
MISE_B, FRAIS_B, FIN_B_JOURS, MAX_B, FIN_JOUR_B = 100.0, 0.002, 30, 3, 0.0004
MISE_C, FRAIS_C, DUREE_C_MIN, STOP_C, RETARD_MAX_C = 100.0, 0.0031, 15, 0.05, 3
COINBASE = "https://api.exchange.coinbase.com"
TITRE = re.compile(r"Binance Will List ([^()]+?) \((\w+)\)", re.I)


def iso(ts):
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def get(url, **kw):
    r = requests.get(url, headers=UA, timeout=15, **kw)
    r.raise_for_status()
    return r.json()


def prix_ailleurs(tok):
    """(plateforme, prix acheteur bid, prix vendeur ask) sur OKX, Gate ou KuCoin."""
    essais = [
        ("OKX", lambda: (lambda d: (float(d["bidPx"]), float(d["askPx"])))(get(f"https://www.okx.com/api/v5/market/ticker?instId={tok}-USDT")["data"][0])),
        ("Gate", lambda: (lambda d: (float(d["highest_bid"]), float(d["lowest_ask"])))(get(f"https://api.gateio.ws/api/v4/spot/tickers?currency_pair={tok}_USDT")[0])),
        ("KuCoin", lambda: (lambda d: (float(d["bestBid"]), float(d["bestAsk"])))(get(f"https://api.kucoin.com/api/v1/market/orderbook/level1?symbol={tok}-USDT")["data"])),
    ]
    for nom, f in essais:
        try:
            b, a = f()
            if b > 0 and a > 0:
                return nom, b, a
        except Exception:
            continue
    return None


def prix_binance(sym):
    try:
        return float(get(f"{BINANCE}/ticker/price", params={"symbol": sym})["price"])
    except Exception:
        return None


def ouverture_binance(sym):
    """Heure d'ouverture (s) du marché sym sur Binance spot, ou None s'il n'existe pas encore."""
    try:
        k = get(f"{BINANCE}/klines", params={"symbol": sym, "interval": "1d", "startTime": 0, "limit": 1})
        return k[0][0] / 1000 if k else None
    except Exception:
        return None


def prix_perp(tok):
    """(source, bid, ask) du contrat perpétuel tok/USDT : OKX swap, sinon Binance spot."""
    for inst in (f"{tok}-USDT-SWAP", f"1000{tok}-USDT-SWAP"):
        try:
            d = get(f"https://www.okx.com/api/v5/market/ticker?instId={inst}")["data"][0]
            b, a = float(d["bidPx"]), float(d["askPx"])
            if b > 0 and a > 0:
                return "OKX perp", b, a
        except Exception:
            pass
    px = prix_binance(tok + "USDT")
    return ("Binance", px, px) if px else None


def piste_c(e, now, J):
    """Ouvertures Coinbase : nouvelles paires -USD, entrée dès la 1re cotation."""
    try:
        prods = get(f"{COINBASE}/products")
        e["source_coinbase"] = "OK"
    except Exception as err:
        e["source_coinbase"] = f"inaccessible ({type(err).__name__})"
        return
    connus = set(e.setdefault("c_connus", []))
    nouveaux = [p["id"] for p in prods if p.get("quote_currency") == "USD" and p["id"] not in connus]
    if not connus:                       # 1er tour : on mémorise l'existant sans trader
        e["c_connus"] = sorted(p["id"] for p in prods)
        return
    e["c_connus"] = sorted(connus | set(nouveaux))
    for pid in nouveaux:
        e.setdefault("c_attente", []).append({"id": pid, "vu": iso(now)})
        J.insert(0, f"{iso(now)} : nouvelle paire Coinbase {pid} repérée, on attend sa 1re cotation")
    for c in list(e.get("c_attente", [])):
        vu = datetime.fromisoformat(c["vu"].replace("Z", "+00:00")).timestamp()
        if now - vu > 14 * 86400:
            e["c_attente"].remove(c); continue
        try:
            bougies = get(f"{COINBASE}/products/{c['id']}/candles", params={"granularity": 60})
        except Exception:
            continue
        if not bougies:
            continue
        e["c_attente"].remove(c)
        debut = min(b[0] for b in bougies) if len(bougies) < 300 else None
        tok = c["id"].split("-")[0]
        if debut is None or now - debut > RETARD_MAX_C * 60:
            J.insert(0, f"{iso(now)} : ouverture Coinbase {c['id']} vue trop tard, pas d'achat")
            continue
        p = prix_perp(tok)
        if not p:
            J.insert(0, f"{iso(now)} : {tok} n'a pas de contrat perpétuel trouvé, pas d'achat")
            continue
        e.setdefault("c_ouverts", []).append({"tok": tok, "source": p[0], "entree": iso(now), "entree_s": now, "prix_entree": p[2]})
        J.insert(0, f"{iso(now)} : ACHAT fictif {tok} ({p[0]}) à {p[2]:.6g} $ juste après l'ouverture Coinbase ({MISE_C:.0f} €), revente dans {DUREE_C_MIN} min")
    for pos in list(e.get("c_ouverts", [])):
        p = prix_perp(pos["tok"])
        if not p:
            continue
        net = p[1] / pos["prix_entree"] - 1 - FRAIS_C
        pos["latent_pct"] = round(net * 100, 2)
        stop = p[1] <= pos["prix_entree"] * (1 - STOP_C)
        if stop or now - pos["entree_s"] >= DUREE_C_MIN * 60:
            eur = MISE_C * net
            e["capital"] = round(e["capital"] + eur, 2)
            e["fermes"].insert(0, {"piste": "C ouverture Coinbase", "tok": pos["tok"], "entree": pos["entree"], "sortie": iso(now),
                                   "prix_entree": pos["prix_entree"], "prix_sortie": p[1], "net_pct": round(net * 100, 2), "euros": round(eur, 2),
                                   "stop": stop})
            J.insert(0, f"{iso(now)} : revente fictive {pos['tok']} {'(stop) ' if stop else ''}{net * 100:+.1f} % ({eur:+.2f} €)")
            e["c_ouverts"].remove(pos)


def tour():
    e = json.loads(FICHIER.read_text()) if FICHIER.exists() else {}
    for k, v in {"capital": CAPITAL, "vus": [], "a_ouverts": [], "b_attente": [], "b_ouverts": [], "fermes": [], "journal": []}.items():
        e.setdefault(k, v)
    now = time.time()
    J = e["journal"]

    # 1) Annonces Binance
    try:
        arts = get(ANNONCES)["data"]["catalogs"][0]["articles"]
        e["source_annonces"] = "OK"
    except Exception as err:
        arts = []
        e["source_annonces"] = f"inaccessible ({type(err).__name__})"
    premier_tour = not e["vus"]
    for a in sorted(arts, key=lambda x: x["releaseDate"]):
        m = TITRE.search(a["title"])
        if not m or a["code"] in e["vus"]:
            continue
        e["vus"].append(a["code"])
        if premier_tour:
            continue  # au 1er tour on mémorise l'existant, sans trader
        tok, t_ann = m.group(2).upper(), a["releaseDate"] / 1000
        age = (now - t_ann) / 60
        J.insert(0, f"{iso(now)} : annonce « {a['title'][:90]} » vue {age:.0f} min après sa sortie")
        e["b_attente"].append({"tok": tok, "annonce": iso(t_ann)})
        if age > RETARD_MAX_A:
            J.insert(0, f"{iso(now)} : achat {tok} MANQUÉ (plus de {RETARD_MAX_A} min de retard)")
            continue
        p = prix_ailleurs(tok)
        if not p:
            J.insert(0, f"{iso(now)} : {tok} introuvable sur OKX/Gate/KuCoin, pas d'achat")
            continue
        e["a_ouverts"].append({"tok": tok, "plateforme": p[0], "entree": iso(now), "entree_s": now, "prix_entree": p[2], "annonce": iso(t_ann)})
        J.insert(0, f"{iso(now)} : ACHAT fictif {tok} sur {p[0]} à {p[2]:.6g} $ ({MISE_A:.0f} €), revente dans {DUREE_A_MIN} min")
    e["vus"] = e["vus"][-200:]

    # 2) Piste A : revente 60 min après l'achat
    for pos in list(e["a_ouverts"]):
        p = prix_ailleurs(pos["tok"])
        if p:
            pos["latent_pct"] = round((p[1] / pos["prix_entree"] - 1 - FRAIS_A) * 100, 2)
        if now - pos["entree_s"] >= DUREE_A_MIN * 60 and p:
            net = p[1] / pos["prix_entree"] - 1 - FRAIS_A
            eur = MISE_A * net
            e["capital"] = round(e["capital"] + eur, 2)
            e["fermes"].insert(0, {"piste": "A annonce", "tok": pos["tok"], "entree": pos["entree"], "sortie": iso(now),
                                   "prix_entree": pos["prix_entree"], "prix_sortie": p[1], "net_pct": round(net * 100, 2), "euros": round(eur, 2)})
            J.insert(0, f"{iso(now)} : revente fictive {pos['tok']} {net * 100:+.1f} % ({eur:+.2f} €)")
            e["a_ouverts"].remove(pos)

    # 3) Piste B : vente 1 jour après l'ouverture du marché sur Binance
    for c in list(e["b_attente"]):
        sym = c["tok"] + "USDT"
        o = ouverture_binance(sym)
        if o is None:
            if now - datetime.fromisoformat(c["annonce"].replace("Z", "+00:00")).timestamp() > 14 * 86400:
                e["b_attente"].remove(c)  # jamais ouvert en USDT : on abandonne
            continue
        if now < o + 86400:
            continue
        e["b_attente"].remove(c)
        if now > o + 4 * 86400:
            J.insert(0, f"{iso(now)} : {sym} existe depuis plus de 4 jours (pas un nouveau marché), pas de vente")
            continue
        if len(e["b_ouverts"]) >= MAX_B:
            J.insert(0, f"{iso(now)} : vente {sym} non prise (déjà {MAX_B} ventes en cours)")
            continue
        px = prix_binance(sym)
        if px:
            e["b_ouverts"].append({"tok": c["tok"], "entree": iso(now), "entree_s": now, "prix_entree": px})
            J.insert(0, f"{iso(now)} : VENTE fictive {sym} à {px:.6g} $ ({MISE_B:.0f} €), tenue {FIN_B_JOURS} jours, stop si le prix double")
    for pos in list(e["b_ouverts"]):
        sym = pos["tok"] + "USDT"
        px = prix_binance(sym)
        if not px:
            continue
        jours = (now - pos["entree_s"]) / 86400
        net = -(px / pos["prix_entree"] - 1) - FRAIS_B - FIN_JOUR_B * jours
        pos["latent_pct"] = round(net * 100, 2)
        pos["jours"] = round(jours, 1)
        stop = px >= 2 * pos["prix_entree"]
        if stop or jours >= FIN_B_JOURS:
            net = max(net, -1.0)
            eur = MISE_B * net
            e["capital"] = round(e["capital"] + eur, 2)
            e["fermes"].insert(0, {"piste": "B vente listing", "tok": pos["tok"], "entree": pos["entree"], "sortie": iso(now),
                                   "prix_entree": pos["prix_entree"], "prix_sortie": px, "net_pct": round(net * 100, 2), "euros": round(eur, 2),
                                   "stop": stop})
            J.insert(0, f"{iso(now)} : fin vente fictive {sym} {'(STOP : prix doublé) ' if stop else ''}{net * 100:+.1f} % ({eur:+.2f} €)")
            e["b_ouverts"].remove(pos)

    # 4) Piste C : ouvertures Coinbase
    piste_c(e, now, J)

    f = e["fermes"]
    e.update({"maj": iso(now), "trades": len(f), "gagnants": sum(1 for x in f if x["net_pct"] > 0),
              "latent_eur": round(sum(MISE_A * p.get("latent_pct", 0) / 100 for p in e["a_ouverts"]) +
                                  sum(MISE_B * p.get("latent_pct", 0) / 100 for p in e["b_ouverts"]) +
                                  sum(MISE_C * p.get("latent_pct", 0) / 100 for p in e.get("c_ouverts", [])), 2),
              "backtest": {"A": "50 annonces 2020-26 : médiane +2,9 %, 62 % gagnants (entrée +5 min, sortie +60 min)",
                           "B": "68 listings 2020-26 : +6,9 %/trade, 71 % gagnants ; 2023-26 jamais vu +5,6 %",
                           "C": "170 ouvertures Coinbase 2021-26 : +0,4 %/trade 2021-23, +1,0 % 2024-26 (entrée +1 min, sortie +15 min)"}})
    e["journal"] = J[:200]
    FICHIER.parent.mkdir(parents=True, exist_ok=True)
    FICHIER.write_text(json.dumps(e, ensure_ascii=False, indent=1))
    print(f"{e['maj']} annonces {e['source_annonces']} A {len(e['a_ouverts'])} B {len(e['b_ouverts'])} attente {len(e['b_attente'])} capital {e['capital']}")


if __name__ == "__main__":
    tour()
