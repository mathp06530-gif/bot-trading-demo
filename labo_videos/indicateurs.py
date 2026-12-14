"""Indicateurs que les fiches de règles peuvent utiliser (tous calculés sans regarder le futur)."""
import numpy as np
import pandas as pd


def _ema(s, n):
    return s.ewm(span=n, adjust=False).mean()


def _rma(s, n):
    return s.ewm(alpha=1 / n, adjust=False).mean()


def _atr(df, n):
    pc = df.close.shift()
    tr = pd.concat([df.high - df.low, (df.high - pc).abs(), (df.low - pc).abs()], axis=1).max(axis=1)
    return _rma(tr, n)


def _rsi(c, n):
    d = c.diff()
    g, p = _rma(d.clip(lower=0), n), _rma(-d.clip(upper=0), n)
    return 100 - 100 / (1 + g / p.replace(0, np.nan))


def _adx(df, n):
    up, dn = df.high.diff(), -df.low.diff()
    pdm = pd.Series(np.where((up > dn) & (up > 0), up, 0.0), df.index)
    mdm = pd.Series(np.where((dn > up) & (dn > 0), dn, 0.0), df.index)
    atr = _atr(df, n)
    pdi, mdi = 100 * _rma(pdm, n) / atr, 100 * _rma(mdm, n) / atr
    return _rma(100 * (pdi - mdi).abs() / (pdi + mdi).replace(0, np.nan), n)


def _supertrend(df, n, m):
    atr = _atr(df, n).to_numpy()
    hl2 = ((df.high + df.low) / 2).to_numpy()
    c = df.close.to_numpy()
    haut, bas = hl2 + m * atr, hl2 - m * atr
    d = np.ones(len(c))
    ligne = np.full(len(c), np.nan)
    for i in range(1, len(c)):
        if c[i - 1] <= haut[i - 1]:
            haut[i] = min(haut[i], haut[i - 1]) if not np.isnan(haut[i - 1]) else haut[i]
        if c[i - 1] >= bas[i - 1]:
            bas[i] = max(bas[i], bas[i - 1]) if not np.isnan(bas[i - 1]) else bas[i]
        d[i] = 1 if c[i] > haut[i - 1] else -1 if c[i] < bas[i - 1] else d[i - 1]
        ligne[i] = bas[i] if d[i] == 1 else haut[i]
    return pd.Series(d, df.index), pd.Series(ligne, df.index)


def calculer(df, nom, p):
    """nom = nom d'indicateur de la fiche ; p = ses réglages (dict)."""
    c = df.close
    n = int(p.get("n", 14))
    if nom in ("close", "open", "high", "low", "volume"):
        return df[nom]
    if nom == "ema":
        return _ema(c, n)
    if nom == "sma":
        return c.rolling(n).mean()
    if nom == "rsi":
        return _rsi(c, n)
    if nom == "atr":
        return _atr(df, n)
    if nom == "adx":
        return _adx(df, n)
    if nom.startswith("macd"):
        f, s, g = int(p.get("rapide", 12)), int(p.get("lente", 26)), int(p.get("signal", 9))
        ligne = _ema(c, f) - _ema(c, s)
        sig = _ema(ligne, g)
        return {"macd": ligne, "macd_signal": sig, "macd_histo": ligne - sig}[nom]
    if nom.startswith("bb_"):
        n = int(p.get("n", 20))
        k = float(p.get("k", 2))
        m, e = c.rolling(n).mean(), c.rolling(n).std()
        return {"bb_milieu": m, "bb_haut": m + k * e, "bb_bas": m - k * e}[nom]
    if nom.startswith("stoch"):
        lo, hi = df.low.rolling(n).min(), df.high.rolling(n).max()
        k = 100 * (c - lo) / (hi - lo).replace(0, np.nan)
        k = k.rolling(int(p.get("lissage", 3))).mean()
        return k if nom == "stoch_k" else k.rolling(int(p.get("d", 3))).mean()
    if nom.startswith("supertrend"):
        d, ligne = _supertrend(df, int(p.get("n", 10)), float(p.get("mult", 3)))
        return d if nom == "supertrend_sens" else ligne
    if nom == "plus_haut":  # plus haut des n bougies PRÉCÉDENTES (sans la bougie en cours)
        return df.high.rolling(n).max().shift()
    if nom == "plus_bas":
        return df.low.rolling(n).min().shift()
    if nom == "volume_moyen":
        return df.volume.rolling(n).mean()
    if nom == "heure":
        return pd.Series(df.index.hour, df.index)
    if nom == "jour_semaine":
        return pd.Series(df.index.dayofweek, df.index)
    raise ValueError(f"indicateur inconnu : {nom}")


NOMS = ["close", "open", "high", "low", "volume", "ema", "sma", "rsi", "atr", "adx", "macd", "macd_signal",
        "macd_histo", "bb_haut", "bb_bas", "bb_milieu", "stoch_k", "stoch_d", "supertrend_sens",
        "supertrend_ligne", "plus_haut", "plus_bas", "volume_moyen", "heure", "jour_semaine"]
