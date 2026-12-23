"""Vérifie depuis GitHub que chaque source de prix répond (aucun ordre, aucun enregistrement)."""
import time

from . import sources as s


def essai(nom, f):
    t = time.time()
    try:
        print(f"OK  {nom} ({time.time() - t:.1f} s) : {str(f())[:300]}", flush=True)
    except Exception as e:
        print(f"KO  {nom} : {type(e).__name__} {str(e)[:200]}", flush=True)


def principal():
    for p, tok in (("Upbit", "SENT"), ("Bithumb", "SENT"), ("Coinbase", "SENT")):
        essai(f"{p} marchés", lambda: len(s.marches(p)))
        essai(f"{p} première minute", lambda: time.strftime("%F %T", time.gmtime(s.premiere_minute(p, tok))))
        essai(f"{p} prix", lambda: s.prix_plateforme(p, tok))
    essai("contrat Binance", lambda: s.symbole_binance("PEPE"))
    essai("contrat choisi", lambda: s.contrat("SENT", time.time()))
    for v in ("Bitget", "Gate", "OKX"):
        c = next((x for x in s._garde("contrats", 600, s._tous).get("SENT", []) if x["venue"] == v), None)
        if not c:
            print("KO ", v, "absent")
            continue
        essai(f"{v} carnet", lambda: [x[:2] for x in s.carnet(c)])
        t = time.time()
        essai(f"{v} bougies récentes", lambda: (lambda b: (len(b), b[0], b[-1]))(s.bougies(c, t - 300, t)))
        essai(f"{v} bougies il y a 30 h", lambda: (lambda b: (len(b), b[0]))(s.bougies(c, t - 30 * 3600, t - 30 * 3600 + 300)))
        essai(f"{v} financement 24 h", lambda: s.financement(c, t - 86400, t))
    for e in ("SPY", "QQQ", "DIA", "IWM"):
        essai(f"Yahoo {e}", lambda: (lambda L, p: (len(L), L[-2:], p))(*s.seances(e)))
    try:
        api = s.capital()
    except Exception as e:
        print("KO  Capital.com", type(e).__name__, str(e)[:300])
        api = None
    if not api:
        print("KO  Capital.com : pas de clés ici")
        return
    for epic in ("US500", "US100", "US30", "RTY", "US2000"):
        def lire(epic=epic):
            m = api.marche(epic)
            i, x = m["instrument"], m["snapshot"]
            return {"bid": x.get("bid"), "offer": x.get("offer"), "statut": x.get("marketStatus"), "nuit": i.get("overnightFee"), "heures": i.get("openingHours", {}).get("tue"), "zone": i.get("openingHours", {}).get("zone")}
        t = time.time()
        try:
            print("OK  Capital", epic, lire(), flush=True)
        except Exception as e:
            print("KO  Capital", epic, type(e).__name__, str(e)[:150])
    api.deconnexion()


if __name__ == "__main__":
    principal()
