"""Bougies Binance gratuites (data.binance.vision), mises en cache sur le disque.

On télécharge les bougies 15 min « spot » mois par mois, puis on regroupe en 1 h / 4 h / 1 jour.
"""
import io
import os
import time
import urllib.request
import zipfile

import numpy as np
import pandas as pd

CACHE = os.environ.get("LABO_VIDEOS_CACHE", os.path.join(os.path.dirname(__file__), ".cache"))
MARCHES = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT"]
DEBUT = (2018, 1)
REGROUPE = {"15m": "15min", "1h": "1h", "4h": "4h", "1d": "1D"}


def _mois(fin):
    a, m = DEBUT
    while (a, m) <= fin:
        yield a, m
        a, m = (a + 1, 1) if m == 12 else (a, m + 1)


def _telecharger(sym, a, m):
    nom = f"{sym}-15m-{a}-{m:02d}"
    p = os.path.join(CACHE, sym, nom + ".npy")
    if os.path.exists(p):
        return np.load(p)
    url = f"https://data.binance.vision/data/spot/monthly/klines/{sym}/15m/{nom}.zip"
    for essai in range(4):
        try:
            brut = urllib.request.urlopen(url, timeout=60).read()
            break
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(1 + 2 * essai)
        except Exception:
            time.sleep(1 + 2 * essai)
    else:
        return None
    with zipfile.ZipFile(io.BytesIO(brut)) as z:
        t = np.loadtxt(z.open(z.namelist()[0]), delimiter=",", usecols=range(6), ndmin=2)
    if len(t) and str(t[0, 0]).startswith("open"):
        t = t[1:]
    t[:, 0] = np.where(t[:, 0] > 1e14, t[:, 0] / 1000, t[:, 0])  # 2025+ : microsecondes
    os.makedirs(os.path.dirname(p), exist_ok=True)
    np.save(p, t)
    return t


def bougies(sym, unite="4h"):
    """DataFrame open/high/low/close/volume indexé en temps UTC."""
    fin = pd.Timestamp.now(tz="UTC") - pd.DateOffset(months=1)
    morceaux = [t for a, m in _mois((fin.year, fin.month)) if (t := _telecharger(sym, a, m)) is not None]
    t = np.concatenate(morceaux)
    df = pd.DataFrame(t[:, 1:6], columns=["open", "high", "low", "close", "volume"],
                      index=pd.to_datetime(t[:, 0].astype("int64"), unit="ms", utc=True))
    df = df[~df.index.duplicated()].sort_index()
    if unite == "15m":
        return df
    return df.resample(REGROUPE[unite]).agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).dropna()
