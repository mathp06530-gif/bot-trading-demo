"""Bougies journalières gratuites : Yahoo (marchés classiques) et Binance (cryptos), gardées sur le disque."""
import os
import time

import numpy as np
import pandas as pd
import requests

from .strategie import Frais

CACHE = os.environ.get("LABO_TORTUE_CACHE", "/tmp/labo_tortue")

# Frais supposés, en part du montant échangé : (écart achat/vente aller-retour, nuit achat/an, nuit vente/an).
# Ordres de grandeur d'un courtier CFD (Capital.com / MT5) ; cryptos = MoonX 0,10 % + financement.
DEVISE = Frais(0.0001, 0.03, 0.03)
METAL = Frais(0.0003, 0.06, 0.01)
MATIERE = Frais(0.0015, 0.04, 0.04)
INDICE = Frais(0.0002, 0.07, 0.01)
TAUX = Frais(0.0003, 0.03, 0.03)
CRYPTO = Frais(0.0010, 0.11, 0.0)

# nom : (source, code, frais, famille)
MARCHES = {
    "EUR/USD": ("yahoo", "EURUSD=X", DEVISE, "devises"),
    "GBP/USD": ("yahoo", "GBPUSD=X", DEVISE, "devises"),
    "USD/JPY": ("yahoo", "JPY=X", DEVISE, "devises"),
    "USD/CAD": ("yahoo", "CAD=X", DEVISE, "devises"),
    "USD/CHF": ("yahoo", "CHF=X", DEVISE, "devises"),
    "Or": ("yahoo", "GC=F", METAL, "métaux"),
    "Argent": ("yahoo", "SI=F", METAL, "métaux"),
    "Cuivre": ("yahoo", "HG=F", MATIERE, "métaux"),
    "Pétrole": ("yahoo", "CL=F", MATIERE, "énergie"),
    "Fioul": ("yahoo", "HO=F", MATIERE, "énergie"),
    "Essence": ("yahoo", "RB=F", MATIERE, "énergie"),
    "Café": ("yahoo", "KC=F", MATIERE, "agricoles"),
    "Sucre": ("yahoo", "SB=F", MATIERE, "agricoles"),
    "Coton": ("yahoo", "CT=F", MATIERE, "agricoles"),
    "Taux US 30 ans": ("yahoo", "ZB=F", TAUX, "taux"),
    "Taux US 10 ans": ("yahoo", "ZN=F", TAUX, "taux"),
    "S&P 500": ("yahoo", "ES=F", INDICE, "indices"),
    "Nasdaq 100": ("yahoo", "NQ=F", INDICE, "indices"),
    "Bitcoin": ("binance", "BTCUSDT", CRYPTO, "cryptos"),
    "Ethereum": ("binance", "ETHUSDT", CRYPTO, "cryptos"),
    "BNB": ("binance", "BNBUSDT", CRYPTO, "cryptos"),
    "XRP": ("binance", "XRPUSDT", CRYPTO, "cryptos"),
    "Solana": ("binance", "SOLUSDT", CRYPTO, "cryptos"),
    "Litecoin": ("binance", "LTCUSDT", CRYPTO, "cryptos"),
    "Cardano": ("binance", "ADAUSDT", CRYPTO, "cryptos"),
    "Dogecoin": ("binance", "DOGEUSDT", CRYPTO, "cryptos"),
    "Chainlink": ("binance", "LINKUSDT", CRYPTO, "cryptos"),
    "Tron": ("binance", "TRXUSDT", CRYPTO, "cryptos"),
}
VIDEO = ["GBP/USD", "EUR/USD", "USD/CAD", "USD/JPY", "Or"]
CRYPTOS = [m for m, v in MARCHES.items() if v[3] == "cryptos"]


def _json(url, params):
    for essai in range(4):
        r = requests.get(url, params=params, timeout=40, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            return r.json()
        time.sleep(2 + 3 * essai)
    r.raise_for_status()


def _yahoo(code):
    d = _json(f"https://query1.finance.yahoo.com/v8/finance/chart/{code}",
              {"period1": 946684800, "period2": int(time.time()), "interval": "1d"})["chart"]["result"][0]
    q = d["indicators"]["quote"][0]
    t = pd.to_datetime(np.array(d["timestamp"]) + d["meta"].get("gmtoffset", 0), unit="s").normalize()
    return pd.DataFrame({k: q[k] for k in ("open", "high", "low", "close")}, index=t, dtype=float)


def _binance(code, unite="1d", debut=1483228800000):
    lignes = []
    while True:
        x = _json("https://data-api.binance.vision/api/v3/klines",
                  {"symbol": code, "interval": unite, "startTime": debut, "limit": 1000})
        lignes += x
        if len(x) < 1000:
            break
        debut = x[-1][0] + 1
    t = np.array([l[:5] for l in lignes], float)
    return pd.DataFrame(t[:, 1:], columns=["open", "high", "low", "close"],
                        index=pd.to_datetime(t[:, 0].astype("int64"), unit="ms"))


def bougies(nom):
    source, code, _, _ = MARCHES[nom]
    p = os.path.join(CACHE, code.replace("=", "_") + ".pkl")
    if os.path.exists(p) and time.time() - os.path.getmtime(p) < 86400:
        return pd.read_pickle(p)
    df = (_yahoo if source == "yahoo" else _binance)(code).dropna()
    df = df[(df > 0).all(axis=1)]                      # pétrole négatif d'avril 2020 retiré
    df = df[df.high > df.low]                          # jours fériés : bougies plates sans échange
    df = df[~df.index.duplicated(keep="last")].sort_index().iloc[:-1]   # bougie du jour pas finie
    df["high"], df["low"] = df.max(axis=1), df.min(axis=1)
    os.makedirs(CACHE, exist_ok=True)
    df.to_pickle(p)
    return df


def chemins_1h(nom, index):
    """Pour chaque jour d'une crypto : ouverture, puis les prix heure par heure dans l'ordre réel."""
    code = MARCHES[nom][1]
    p = os.path.join(CACHE, code + "-1h.pkl")
    if os.path.exists(p):
        h = pd.read_pickle(p)
    else:
        h = _binance(code, "1h", 1577836800000)        # depuis 2020
        h.to_pickle(p)
    o, ht, b, c = h[["open", "high", "low", "close"]].to_numpy().T
    pts = np.where((c >= o)[:, None], np.stack([o, b, ht, c], 1), np.stack([o, ht, b, c], 1))
    par_jour = dict(iter(pd.Series(range(len(h)), index=h.index).groupby(h.index.normalize())))
    return [np.concatenate([[pts[k.iloc[0], 0]], pts[k.to_numpy()].ravel()])
            if (k := par_jour.get(t)) is not None and len(k) == 24 else None for t in index]


def frais(nom):
    return MARCHES[nom][2]


def melanger(df, graine):
    """Témoin : mêmes bougies, ordre des jours tiré au hasard. Toute tendance disparaît."""
    x = np.log(df[["open", "high", "low", "close"]].to_numpy())
    veille = np.concatenate([[x[0, 0]], x[:-1, 3]])
    rel = (x - veille[:, None])[np.random.default_rng(graine).permutation(len(x))]
    cl = np.cumsum(rel[:, 3]) + x[0, 0]
    av = np.concatenate([[x[0, 0]], cl[:-1]])
    return pd.DataFrame(np.exp(rel + av[:, None]), columns=["open", "high", "low", "close"], index=df.index)
