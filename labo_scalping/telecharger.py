"""Télécharge les bougies 1 min des contrats perpétuels Binance (data.binance.vision)
et les range en un fichier .npz par crypto : temps, ouverture, haut, bas, clôture, volume, volume acheteur.
Usage : python telecharger.py DOSSIER_SORTIE
"""
import io, sys, zipfile, urllib.request, concurrent.futures as cf
import numpy as np, pandas as pd
from pathlib import Path

CRYPTOS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "ADA", "BNB", "LINK", "AVAX", "LTC"]
MOIS = pd.period_range("2021-01", "2026-11", freq="M")
URL = "https://data.binance.vision/data/futures/um/monthly/klines/{s}USDT/1m/{s}USDT-1m-{m}.zip"

def un_mois(s, m):
    try:
        with urllib.request.urlopen(URL.format(s=s, m=m), timeout=120) as r:
            z = zipfile.ZipFile(io.BytesIO(r.read()))
        df = pd.read_csv(z.open(z.namelist()[0]), header=None)
        if not str(df.iloc[0, 0]).isdigit():
            df = df.iloc[1:]
        return df.iloc[:, [0, 1, 2, 3, 4, 5, 9]].astype(float).values
    except Exception as e:
        print("manque", s, m, e, flush=True)
        return None

def main(sortie):
    sortie = Path(sortie); sortie.mkdir(parents=True, exist_ok=True)
    for s in CRYPTOS:
        f = sortie / f"{s}.npz"
        if f.exists():
            continue
        with cf.ThreadPoolExecutor(12) as ex:
            parts = [p for p in ex.map(lambda m: un_mois(s, m), MOIS) if p is not None]
        a = np.concatenate(parts)
        a = a[np.argsort(a[:, 0])]
        t = (a[:, 0] // 1000).astype(np.int64)
        if t[0] > 1e12: t = t // 1000
        np.savez(f, t=t, o=a[:, 1], h=a[:, 2], l=a[:, 3], c=a[:, 4], v=a[:, 5], vb=a[:, 6])
        print(s, len(a), "bougies", flush=True)

if __name__ == "__main__":
    main(sys.argv[1])
