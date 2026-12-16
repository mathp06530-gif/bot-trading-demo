"""Bougies Binance gratuites (data.binance.vision), mises en cache sur le disque.

1 min (depuis 2021), 5 min (depuis 2020), 15 min (depuis 2018) regroupées en 1 h / 4 h / 1 jour.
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
# Source téléchargée selon l'unité de la stratégie (le 1 min pèse lourd : on part de 2021).
SOURCE = {"1m": ("1m", (2021, 1)), "5m": ("5m", (2020, 1))}
SOURCE_DEFAUT = ("15m", (2018, 1))
REGROUPE = {"15m": "15min", "30m": "30min", "1h": "1h", "4h": "4h", "1d": "1D"}


def _mois(debut, fin):
    a, m = debut
    while (a, m) <= fin:
        yield a, m
        a, m = (a + 1, 1) if m == 12 else (a, m + 1)


def _telecharger(sym, a, m, src):
    nom = f"{sym}-{src}-{a}-{m:02d}"
    p = os.path.join(CACHE, sym, nom + ".npy")
    if os.path.exists(p):
        return np.load(p)
    url = f"https://data.binance.vision/data/spot/monthly/klines/{sym}/{src}/{nom}.zip"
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
    src, debut = SOURCE.get(unite, SOURCE_DEFAUT)
    morceaux = [t for a, m in _mois(debut, (fin.year, fin.month)) if (t := _telecharger(sym, a, m, src)) is not None]
    t = np.concatenate(morceaux)
    df = pd.DataFrame(t[:, 1:6], columns=["open", "high", "low", "close", "volume"],
                      index=pd.to_datetime(t[:, 0].astype("int64"), unit="ms", utc=True))
    df = df[~df.index.duplicated()].sort_index()
    if unite == src:
        return df
    return df.resample(REGROUPE[unite]).agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).dropna()
