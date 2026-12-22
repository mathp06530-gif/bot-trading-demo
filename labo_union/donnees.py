"""Données gratuites Binance (contrats USDT), gardées en cache.

- 1 min depuis 2021 pour 5 grandes cryptos (prédiction des bougies) ;
- 4 h depuis 2020 pour TOUS les contrats, y compris ceux qui ont disparu depuis (pas de biais du survivant) ;
- vrais frais de financement.
"""
import io
import os
import re
import time
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

CACHE = os.environ.get("LABO_UNION_CACHE", os.path.join(os.path.dirname(__file__), ".cache"))
GRANDES = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "BNBUSDT"]
FIN = "2026-11"
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
RACINE = "https://data.binance.vision/"
COLS = ["open", "high", "low", "close", "volume", "achats", "nb"]


def _get(url):
    for essai in range(6):
        try:
            return urllib.request.urlopen(url, timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
        except Exception:
            pass
        time.sleep(1 + 2 * essai)
    raise RuntimeError(url)


def _lister(prefixe, dossiers=False):
    sortie, marque = [], ""
    while True:
        x = _get(f"{S3}?prefix={prefixe}&marker={marque}" + ("&delimiter=/" if dossiers else "")).decode()
        trouve = re.findall(r"<CommonPrefixes><Prefix>(.*?)</Prefix>" if dossiers else r"<Key>(.*?)</Key>", x)
        sortie += trouve
        if "<IsTruncated>true" not in x or not trouve:
            return sortie
        marque = trouve[-1]


def _zip(cle):
    brut = _get(RACINE + cle)
    if brut is None:
        return None
    with zipfile.ZipFile(io.BytesIO(brut)) as z:
        t = pd.read_csv(z.open(z.namelist()[0]), header=None, low_memory=False)
    t = t[pd.to_numeric(t[0], errors="coerce").notna()].astype({0: "float64"})
    ms = np.where(t[0] > 1e14, t[0] / 1000, t[0]).astype("int64")
    t.index = pd.to_datetime(ms, unit="ms", utc=True)
    return t


def _cles(prefixe, debut):
    r = []
    for c in _lister(prefixe):
        m = re.search(r"-(\d{4}-\d{2})\.zip$", c)
        if m and debut <= m.group(1) <= FIN:
            r.append(c)
    return r


def _assembler(morceaux):
    t = pd.concat([m for m in morceaux if m is not None])
    return t[~t.index.duplicated()].sort_index()


def bougies(sym, unite, debut="2020-01", fils=8):
    p = os.path.join(CACHE, unite, f"{sym}.pkl")
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        cles = _cles(f"data/futures/um/monthly/klines/{sym}/{unite}/", debut)
        if not cles:
            return None
        with ThreadPoolExecutor(fils) as ex:
            t = _assembler(list(ex.map(_zip, cles)))
        d = t[[1, 2, 3, 4, 7, 10, 8]].astype("float64")
        d.columns = COLS
        d.to_pickle(p)
    return pd.read_pickle(p)


def financement(sym):
    p = os.path.join(CACHE, "financement", f"{sym}.pkl")
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        cles = _cles(f"data/futures/um/monthly/fundingRate/{sym}/", "2020-01")
        if cles:
            with ThreadPoolExecutor(8) as ex:
                s = _assembler(list(ex.map(_zip, cles)))[2].astype(float)
        else:
            s = pd.Series(dtype=float, index=pd.DatetimeIndex([], tz="UTC"))
        s.to_pickle(p)
    return pd.read_pickle(p)


def symboles():
    return [s for s in (d.rstrip("/").split("/")[-1] for d in _lister("data/futures/um/monthly/klines/", True))
            if re.fullmatch(r"[A-Z0-9]+USDT", s)]


def regrouper(df, regle):
    return df.resample(regle).agg({"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum",
                                   "achats": "sum", "nb": "sum"}).dropna()


def tout_telecharger():
    for s in GRANDES:
        print(s, len(bougies(s, "1m", "2021-01", 12)), flush=True)
    S = symboles()
    print(len(S), "contrats", flush=True)
    with ThreadPoolExecutor(8) as ex:
        n = sum(x is not None for x in ex.map(lambda s: bougies(s, "4h"), S))
    print(n, "contrats 4 h", flush=True)


if __name__ == "__main__":
    tout_telecharger()
