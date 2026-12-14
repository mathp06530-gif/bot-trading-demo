"""Écart achat/vente réel (meilleur prix d'achat / de vente) des perpétuels Binance sur une journée
(bookTicker, data.binance.vision). Sert à juger le market making : gain brut max par aller-retour
= l'écart, à comparer aux 4 pb de frais maker MoonX (2 x 0,02 %).
Usage : python ecart.py DOSSIER_TEMP JOUR SYMBOLES..."""
import sys, io, zipfile, urllib.request, numpy as np, pandas as pd, os
URL = "https://data.binance.vision/data/futures/um/daily/bookTicker/{s}USDT/{s}USDT-bookTicker-{j}.zip"
tmp, jour = sys.argv[1], sys.argv[2]
for s in sys.argv[3:]:
    f = os.path.join(tmp, f"{s}.zip")
    urllib.request.urlretrieve(URL.format(s=s, j=jour), f)
    z = zipfile.ZipFile(f)
    ecarts = []
    for ch in pd.read_csv(z.open(z.namelist()[0]), chunksize=2_000_000):
        b, a = ch["best_bid_price"].values, ch["best_ask_price"].values
        ecarts.append((a - b) / ((a + b) / 2) * 1e4)
    e = np.concatenate(ecarts)
    print(f"{s}: {len(e)} mises à jour, écart médian {np.median(e):.2f} pb, moyen {e.mean():.2f} pb, 90e centile {np.percentile(e,90):.2f} pb", flush=True)
    os.remove(f)
