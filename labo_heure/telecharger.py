"""Télécharge les bougies Capital.com démo (prix acheteur ET vendeur) pour le labo « une heure max »."""
import csv
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from armee.capital import CapitalDemo  # noqa: E402

DOSSIER = Path(sys.argv[1] if len(sys.argv) > 1 else "donnees_heure")
HEURE = ["US500", "US100", "US30", "DE40", "UK100", "EURUSD", "GBPUSD", "AUDUSD", "NZDUSD", "USDJPY", "USDCHF",
         "USDCAD", "GOLD", "SILVER", "BTCUSD", "ETHUSD"]
QUART = ["US500", "US100", "US30", "DE40"]


def telecharger(api, epic, unite, minutes, jours):
    f = DOSSIER / f"{epic}_{unite}.csv"
    if f.exists() and f.stat().st_size > 10000:
        print(f"{epic} {unite} : déjà en cache")
        return
    fin = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    debut_total = fin - timedelta(days=jours)
    pas = timedelta(minutes=minutes * 900)
    lignes, a, vides = {}, fin, 0
    while a > debut_total and vides < 4:
        de = max(a - pas, debut_total)
        try:
            prix = api._requete("GET", f"/prices/{epic}", params={
                "resolution": unite, "max": 1000,
                "from": de.strftime("%Y-%m-%dT%H:%M:%S"), "to": a.strftime("%Y-%m-%dT%H:%M:%S")}).get("prices", [])
        except Exception as e:
            print(f"{epic} {unite} {de} : {str(e)[:120]}")
            prix = []
        vides = vides + 1 if not prix else 0
        for b in prix:
            lignes[b["snapshotTimeUTC"]] = [b["snapshotTimeUTC"]] + [b[k].get(c) for k in (
                "openPrice", "highPrice", "lowPrice", "closePrice") for c in ("bid", "ask")]
        a = de
        time.sleep(0.25)
    with open(f, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["date", "open_bid", "open_ask", "high_bid", "high_ask", "low_bid", "low_ask", "close_bid", "close_ask"])
        for k in sorted(lignes):
            w.writerow(lignes[k])
    print(f"{epic} {unite} : {len(lignes)} bougies, {min(lignes) if lignes else '-'} -> {max(lignes) if lignes else '-'}", flush=True)


if __name__ == "__main__":
    api = CapitalDemo(*(os.environ[n].strip() for n in ("CAPITAL_API_KEY", "CAPITAL_IDENTIFIER", "CAPITAL_PASSWORD")))
    api.connexion()
    DOSSIER.mkdir(parents=True, exist_ok=True)
    for e in HEURE:
        telecharger(api, e, "HOUR", 60, 3650)
    for e in QUART:
        telecharger(api, e, "MINUTE_15", 15, 1100)
    api.deconnexion()
