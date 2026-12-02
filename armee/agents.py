"""Les soldats de l'armée : chacun lit le graphique à sa façon et dit « acheter » (+1), « vendre » (-1) ou rien (0).

Chaque fonction reçoit un tableau de bougies FERMÉES (colonnes o, h, l, c = prix milieu) et renvoie une série
de signaux, un par bougie. Un signal sur la bougie i veut dire : entrer à l'ouverture de la bougie suivante.
Aucun soldat ne regarde le futur (seulement les bougies déjà fermées).
"""
import numpy as np
import pandas as pd


# --- Indicateurs -----------------------------------------------------------
def ema(s: pd.Series, n: int) -> pd.Series:
    return s.ewm(span=n, adjust=False).mean()


def atr(df: pd.DataFrame, n: int = 14) -> pd.Series:
    pc = df["c"].shift(1)
    tr = pd.concat([df["h"] - df["l"], (df["h"] - pc).abs(), (df["l"] - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()


def rsi(s: pd.Series, n: int = 14) -> pd.Series:
    d = s.diff()
    hausse = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    baisse = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + hausse / baisse.replace(0, np.nan))


def _premier(cond: pd.Series) -> pd.Series:
    """Vrai seulement à la première bougie où la condition devient vraie (évite de répéter le signal)."""
    cond = cond.fillna(False).astype(bool)
    return cond & ~cond.shift(1, fill_value=False)


def _signal(achat: pd.Series, vente: pd.Series) -> pd.Series:
    s = pd.Series(0, index=achat.index, dtype=int)
    s[achat.fillna(False).astype(bool)] = 1
    s[vente.fillna(False).astype(bool)] = -1
    return s


# --- Les soldats -------------------------------------------------------------
def tendance(df):
    """Suit la tendance : EMA 20 au-dessus de l'EMA 50, le prix revient toucher l'EMA 20 puis repart."""
    e20, e50 = ema(df["c"], 20), ema(df["c"], 50)
    achat = (e20 > e50) & (df["c"] > e50) & (df["l"] <= e20) & (df["c"] > e20) & (df["c"] > df["o"])
    vente = (e20 < e50) & (df["c"] < e50) & (df["h"] >= e20) & (df["c"] < e20) & (df["c"] < df["o"])
    return _signal(_premier(achat), _premier(vente))


def cassure(df):
    """Cassure : la clôture dépasse le plus haut (ou le plus bas) des 20 dernières bougies."""
    haut = df["h"].rolling(20).max().shift(1)
    bas = df["l"].rolling(20).min().shift(1)
    return _signal(_premier(df["c"] > haut), _premier(df["c"] < bas))


def rebond(df):
    """Rebond : le prix est allé trop loin (RSI extrême + sortie des bandes de Bollinger), on parie sur le retour."""
    m = df["c"].rolling(20).mean()
    et = df["c"].rolling(20).std()
    r = rsi(df["c"], 14)
    achat = (r < 25) & (df["c"] < m - 2 * et)
    vente = (r > 75) & (df["c"] > m + 2 * et)
    return _signal(_premier(achat), _premier(vente))


def elan(df):
    """Élan : croisement du MACD dans le sens de la grande tendance (EMA 200)."""
    macd = ema(df["c"], 12) - ema(df["c"], 26)
    ligne = ema(macd, 9)
    e200 = ema(df["c"], 200)
    croise_haut = (macd > ligne) & (macd.shift(1) <= ligne.shift(1))
    croise_bas = (macd < ligne) & (macd.shift(1) >= ligne.shift(1))
    return _signal(croise_haut & (df["c"] > e200), croise_bas & (df["c"] < e200))


def supertrend(df, n: int = 10, mult: float = 3.0):
    """Supertrend : la ligne de tendance change de côté."""
    a = atr(df, n).to_numpy()
    h, l, c = df["h"].to_numpy(), df["l"].to_numpy(), df["c"].to_numpy()
    mid = (h + l) / 2
    haut_b, bas_b = mid + mult * a, mid - mult * a
    sens = np.ones(len(df), dtype=int)
    fh, fb = haut_b.copy(), bas_b.copy()
    for i in range(1, len(df)):
        fh[i] = haut_b[i] if (haut_b[i] < fh[i - 1] or c[i - 1] > fh[i - 1]) else fh[i - 1]
        fb[i] = bas_b[i] if (bas_b[i] > fb[i - 1] or c[i - 1] < fb[i - 1]) else fb[i - 1]
        if c[i] > fh[i - 1]:
            sens[i] = 1
        elif c[i] < fb[i - 1]:
            sens[i] = -1
        else:
            sens[i] = sens[i - 1]
    s = pd.Series(sens, index=df.index)
    change = s != s.shift(1)
    change.iloc[: n + 1] = False
    return _signal(change & (s == 1), change & (s == -1))


SOLDATS = {
    "tendance": tendance,
    "cassure": cassure,
    "rebond": rebond,
    "elan": elan,
    "supertrend": supertrend,
}

NOMS = {
    "tendance": "Tendance (retour sur EMA 20)",
    "cassure": "Cassure 20 bougies",
    "rebond": "Rebond (RSI + Bollinger)",
    "elan": "Élan (MACD + EMA 200)",
    "supertrend": "Supertrend",
}
