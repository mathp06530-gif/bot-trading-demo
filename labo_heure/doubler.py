"""LABO « DOUBLER EN 14 JOURS » (2/12/2026, demande de Mathis : doubler ou tripler la mise en 7 à 14 jours, méthodes
d'influenceurs comprises). Aucun ordre.

1. On code les méthodes les plus répandues chez les influenceurs (YouTube, TikTok, X), avec leurs règles publiques :
   croisement EMA 9/21 + RSI, rebond RSI + Bollinger, « chasse aux stops » de la séance asiatique (SMC/ICT),
   « Silver Bullet » ICT (10 h-11 h New York, FVG), rebond sur la VWAP, cassure Donchian (tortues), Supertrend 15 min,
   + nos pistes du labo (capture du financement BTC) + des entrées AU HASARD (pile ou face, la référence).
2. Chaque trade est rejoué sur les bougies 5 min des perpétuels (BTC, ETH, SOL, 2020-2026) avec les frais MoonX/BYDFi
   au marché (0,06 % par côté + 0,01 % de glissement) ; stop d'abord si stop et objectif dans la même bougie.
3. On rejoue CHAQUE fenêtre de 14 jours (et 7 jours) depuis 2021 avec plusieurs façons de miser (risque par trade,
   levier max 100, « pyramide » qui augmente la mise après un gain, martingale qui double après une perte) et on
   compte : % de fenêtres où la mise est doublée, triplée, et % où le compte est détruit (-90 % ou liquidé).

Usage : python labo_heure/doubler.py <dossier_binance> <rapport.md> <resultats.json>
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from crypto import bougies, financement, capture_financement  # noqa: E402

FRAIS = 0.0013  # aller-retour au marché : 2 x 0,06 % + glissement
FRAIS_LIMITE = 0.0004
SYMB = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]
LEVIER_MAX = 100
RNG = np.random.default_rng(11)


# --------------------------------------------------------------------------- indicateurs
def ema(x, n):
    return x.ewm(span=n, adjust=False).mean()


def rsi(c, n=14):
    d = c.diff()
    g = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    p = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + g / p)


def atr(d, n=14):
    pc = d.close.shift()
    tr = np.maximum(d.high - d.low, np.maximum((d.high - pc).abs(), (d.low - pc).abs()))
    return tr.ewm(alpha=1 / n, adjust=False).mean()


def en15(d):
    return d.resample("15min").agg({"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).dropna()


# --------------------------------------------------------------------------- rejouer un trade
def rejouer(d, signaux, frais=FRAIS):
    """signaux : (i_entree, sens, stop, objectif|None, i_sortie_max). Renvoie un DataFrame : t, net (en % du prix,
    frais déduits), risque (distance du stop en %), pire (pire écart contre nous en %)."""
    o, h, l, c, idx = d.open.to_numpy(), d.high.to_numpy(), d.low.to_numpy(), d.close.to_numpy(), d.index
    out, libre = [], -1
    for i, s, stop, obj, jmax in signaux:
        if i <= libre or i >= len(d):
            continue
        e = o[i]
        risque = abs(e - stop) / e
        if not (0.0005 < risque < 0.2) or (s > 0 and stop >= e) or (s < 0 and stop <= e):
            continue
        jmax = min(jmax, len(d) - 1)
        sortie, pire, j = c[jmax], 0.0, jmax
        for j in range(i, jmax + 1):
            if s > 0:
                pire = max(pire, (e - l[j]) / e)
                if l[j] <= stop:
                    sortie = stop; break
                if obj is not None and h[j] >= obj:
                    sortie = obj; break
            else:
                pire = max(pire, (h[j] - e) / e)
                if h[j] >= stop:
                    sortie = stop; break
                if obj is not None and l[j] <= obj:
                    sortie = obj; break
        else:
            j = jmax
        out.append((idx[i], s * (sortie / e - 1) - frais, risque, min(pire, risque + 0.002)))
        libre = j
    return pd.DataFrame(out, columns=["t", "net", "risque", "pire"])


# --------------------------------------------------------------------------- méthodes d'influenceurs
def ema_croisement(d):
    e9, e21, r = ema(d.close, 9), ema(d.close, 21), rsi(d.close)
    haut = (e9 > e21) & (e9.shift() <= e21.shift()) & (r > 50)
    bas = (e9 < e21) & (e9.shift() >= e21.shift()) & (r < 50)
    lo5, hi5 = d.low.rolling(5).min(), d.high.rolling(5).max()
    out = []
    for i in np.where(haut | bas)[0]:
        if i + 1 >= len(d):
            continue
        s = 1 if haut.iloc[i] else -1
        e = d.open.iloc[i + 1]
        stop = lo5.iloc[i] if s > 0 else hi5.iloc[i]
        out.append((i + 1, s, stop, e + s * 2 * abs(e - stop), i + 48))
    return out


def rsi_bollinger(d):
    m, et, r, a = d.close.rolling(20).mean(), d.close.rolling(20).std(), rsi(d.close), atr(d)
    out = []
    for i in np.where(((d.close < m - 2 * et) & (r < 30)) | ((d.close > m + 2 * et) & (r > 70)))[0]:
        if i + 1 >= len(d):
            continue
        s = 1 if d.close.iloc[i] < m.iloc[i] else -1
        e = d.open.iloc[i + 1]
        out.append((i + 1, s, e - s * 1.5 * a.iloc[i], m.iloc[i], i + 24))
    return out


def chasse_asie(d15):
    """SMC/ICT : la séance d'Asie (0 h-8 h UTC) fait un plus haut/bas ; entre 8 h et 16 h UTC, une bougie 15 min
    perce ce niveau puis clôture à l'intérieur (« prise de liquidité ») -> on part dans l'autre sens, stop au-delà
    de la mèche, objectif 2R. 1 trade par jour."""
    out = []
    jours = d15.groupby(d15.index.date)
    pos = pd.Series(np.arange(len(d15)), index=d15.index)
    for _, g in jours:
        asie = g[g.index.hour < 8]
        if len(asie) < 28:
            continue
        hi, lo = asie.high.max(), asie.low.min()
        for t, b in g[(g.index.hour >= 8) & (g.index.hour < 16)].iterrows():
            i = pos[t]
            if b.high > hi and b.close < hi:
                e = d15.open.iloc[i + 1] if i + 1 < len(d15) else None
                if e:
                    stop = b.high * 1.0005
                    out.append((i + 1, -1, stop, e - 2 * (stop - e), i + 32))
                break
            if b.low < lo and b.close > lo:
                e = d15.open.iloc[i + 1] if i + 1 < len(d15) else None
                if e:
                    stop = b.low * 0.9995
                    out.append((i + 1, 1, stop, e + 2 * (e - stop), i + 32))
                break
    return out


def silver_bullet(d):
    """ICT Silver Bullet : entre 10 h et 11 h New York, 1er « FVG » (trou entre la bougie i-2 et la bougie i) ->
    entrée dans son sens, stop sous/sur la bougie i-1, objectif 2R. 1 trade par jour."""
    ny = d.index.tz_convert("America/New_York")
    fen = (ny.hour == 10)
    out, vu = [], set()
    h, l, o = d.high.to_numpy(), d.low.to_numpy(), d.open.to_numpy()
    for i in np.where(fen)[0]:
        jour = ny[i].date()
        if jour in vu or i < 2 or i + 1 >= len(d):
            continue
        if l[i] > h[i - 2]:
            s, stop = 1, l[i - 1]
        elif h[i] < l[i - 2]:
            s, stop = -1, h[i - 1]
        else:
            continue
        vu.add(jour)
        e = o[i + 1]
        out.append((i + 1, s, stop, e + s * 2 * abs(e - stop), i + 36))
    return out


def vwap_rebond(d):
    tp = (d.high + d.low + d.close) / 3
    jour = d.index.date
    vw = (tp * d.volume).groupby(jour).cumsum() / d.volume.groupby(jour).cumsum()
    e50, a = ema(d.close, 50), atr(d)
    au_dessus = (d.close > vw).rolling(12).sum() == 12
    en_dessous = (d.close < vw).rolling(12).sum() == 12
    long_ = au_dessus.shift() & (d.low <= vw) & (d.close > vw) & (e50 > e50.shift(12))
    court = en_dessous.shift() & (d.high >= vw) & (d.close < vw) & (e50 < e50.shift(12))
    out = []
    for i in np.where(long_.fillna(False) | court.fillna(False))[0]:
        if i + 1 >= len(d):
            continue
        s = 1 if long_.iloc[i] else -1
        e = d.open.iloc[i + 1]
        stop = vw.iloc[i] - s * a.iloc[i]
        out.append((i + 1, s, stop, e + s * 2 * abs(e - stop), i + 48))
    return out


def donchian(d15):
    hi, lo, a = d15.high.rolling(20).max().shift(), d15.low.rolling(20).min().shift(), atr(d15)
    h10, l10 = d15.low.rolling(10).min(), d15.high.rolling(10).max()
    out = []
    c = d15.close.to_numpy()
    for i in np.where((d15.close > hi) | (d15.close < lo))[0]:
        if i + 1 >= len(d15):
            continue
        s = 1 if c[i] > hi.iloc[i] else -1
        e = d15.open.iloc[i + 1]
        # sortie : cassure du canal 10 inverse (cherchée en avant, au plus 4 jours)
        j = i + 1
        lim = min(i + 384, len(d15) - 1)
        while j < lim and not ((s > 0 and c[j] < h10.iloc[j - 1]) or (s < 0 and c[j] > l10.iloc[j - 1])):
            j += 1
        out.append((i + 1, s, e - s * 2 * a.iloc[i], None, j))
    return out


def supertrend(d15, n=10, k=3.0):
    a = atr(d15, n).to_numpy()
    h, l, c = d15.high.to_numpy(), d15.low.to_numpy(), d15.close.to_numpy()
    mid = (h + l) / 2
    haut, bas = mid + k * a, mid - k * a
    st, sens = np.zeros(len(c)), np.ones(len(c))
    for i in range(1, len(c)):
        if sens[i - 1] > 0:
            bas[i] = max(bas[i], bas[i - 1]) if c[i - 1] > bas[i - 1] else bas[i]
            sens[i] = -1 if c[i] < bas[i] else 1
        else:
            haut[i] = min(haut[i], haut[i - 1]) if c[i - 1] < haut[i - 1] else haut[i]
            sens[i] = 1 if c[i] > haut[i] else -1
        st[i] = bas[i] if sens[i] > 0 else haut[i]
    flips = np.where(sens[1:] != sens[:-1])[0] + 1
    out = []
    for k_, i in enumerate(flips):
        if i + 1 >= len(c):
            continue
        fin = flips[k_ + 1] if k_ + 1 < len(flips) else len(c) - 1
        out.append((i + 1, int(sens[i]), st[i], None, fin))
    return out


def hasard(d):
    """Pile ou face toutes les 4 heures, stop 1 ATR, objectif 2R : la référence « aucune méthode »."""
    a = atr(d)
    out = []
    for i in range(300, len(d) - 1, 48):
        s = 1 if RNG.random() < 0.5 else -1
        e = d.open.iloc[i + 1]
        out.append((i + 1, s, e - s * a.iloc[i], e + s * 2 * a.iloc[i], i + 48))
    return out


# --------------------------------------------------------------------------- fenêtres de 14 jours
MISES = {
    "prudent : 2 % risqués par trade": ("fixe", 0.02),
    "agressif : 10 % par trade": ("fixe", 0.10),
    "très agressif : 25 % par trade": ("fixe", 0.25),
    "tout ou rien : 50 % par trade": ("fixe", 0.50),
    "pyramide : 10 %, x2 après chaque gain (max 50 %)": ("pyramide", 0.10),
    "martingale : 5 %, x2 après chaque perte": ("martingale", 0.05),
}


def fenetres(tr, jours, mise):
    mode, base = MISES[mise]
    tr = tr.sort_values("t").reset_index(drop=True)
    net, risque, pire = tr.net.to_numpy(), tr.risque.to_numpy(), tr.pire.to_numpy()
    debuts = pd.date_range(pd.Timestamp("2021-01-01", tz="UTC"), tr.t.max() - pd.Timedelta(days=jours), freq="3D")
    finaux = []
    for d0 in debuts:
        a = tr.t.searchsorted(d0)
        b = tr.t.searchsorted(d0 + pd.Timedelta(days=jours))
        cap, r = 1.0, base
        for k in range(a, b):
            notion = min(r * cap / risque[k], LEVIER_MAX * cap)
            if notion * pire[k] >= cap * 0.98:  # liquidé (marge isolée = tout le compte)
                cap = 0.0
                break
            gain = notion * net[k]
            cap += gain
            if mode == "pyramide":
                r = min(r * 2, 0.5) if gain > 0 else base
            elif mode == "martingale":
                r = base if gain > 0 else min(r * 2, 1.0)
            if cap <= 0.1:
                break
        finaux.append(cap)
    f = np.array(finaux)
    return {"fenetres": len(f), "double_pct": round(100 * (f >= 2).mean(), 1), "triple_pct": round(100 * (f >= 3).mean(), 1),
            "detruit_pct": round(100 * (f <= 0.1).mean(), 1), "perd_pct": round(100 * (f < 1).mean(), 1),
            "mediane": round(float(np.median(f)), 2) if len(f) else None}


def levier_simple(d, jours, lev):
    """Référence : acheter et garder (ou vendre) avec un levier, liquidé si le prix touche -1/levier."""
    j = d.resample("1D").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    res = {"achat": [], "vente": []}
    for k in range(len(j) - jours):
        if j.index[k] < pd.Timestamp("2021-01-01", tz="UTC"):
            continue
        e = j.open.iloc[k]
        w = j.iloc[k:k + jours]
        for sens in ("achat", "vente"):
            if sens == "achat":
                liq = (e - w.low.min()) / e >= 1 / lev
                r = w.close.iloc[-1] / e - 1
            else:
                liq = (w.high.max() - e) / e >= 1 / lev
                r = 1 - w.close.iloc[-1] / e
            res[sens].append(0.0 if liq else max(1 + lev * (r - FRAIS), 0))
    return {s: {"double_pct": round(100 * (np.array(v) >= 2).mean(), 1), "triple_pct": round(100 * (np.array(v) >= 3).mean(), 1),
                "detruit_pct": round(100 * (np.array(v) <= 0.1).mean(), 1)} for s, v in res.items()}


def principal():
    dossier, rapport, sortie = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    res, refs, stats = [], {}, []
    for s in SYMB:
        d = bougies(dossier, s)
        if d is None:
            continue
        d = d[d.index >= pd.Timestamp("2020-06-01", tz="UTC")]
        d15 = en15(d)
        f = financement(dossier, s)
        methodes = [
            ("EMA 9/21 + RSI, 5 min, 2R", d, ema_croisement(d), FRAIS),
            ("RSI + Bollinger, 5 min, retour moyenne", d, rsi_bollinger(d), FRAIS),
            ("Chasse aux stops d'Asie (SMC/ICT), 15 min, 2R", d15, chasse_asie(d15), FRAIS),
            ("Silver Bullet ICT 10h-11h NY, 2R", d, silver_bullet(d), FRAIS),
            ("Rebond VWAP, 5 min, 2R", d, vwap_rebond(d), FRAIS),
            ("Cassure Donchian 20 (tortues), 15 min", d15, donchian(d15), FRAIS),
            ("Supertrend 10/3, 15 min", d15, supertrend(d15), FRAIS),
            ("PILE OU FACE (référence), stop 1 ATR, 2R", d, hasard(d), FRAIS),
        ]
        if s == "BTCUSDT":
            cap = [(d.index.get_loc(t), sg, (d.open[t] * (1 - 0.01 * sg)), None, d.index.get_loc(t) + 11)
                   for t, sg, _ in capture_financement(d, f) if t in d.index]
            methodes.append(("Capture du financement BTC (labo), ordres limite", d, cap, FRAIS_LIMITE))
        for nom, base, sig, fr in methodes:
            tr = rejouer(base, sig, fr)
            if len(tr) < 30:
                continue
            gagn = (tr.net > 0).mean()
            r_moy = (tr.net / tr.risque).mean()
            stats.append({"methode": nom, "marche": s, "trades": len(tr), "gagnants_pct": round(100 * gagn, 1),
                          "R_moyen_net": round(r_moy, 3), "net_moyen_pb": round(1e4 * tr.net.mean(), 2),
                          "trades_par_14j": round(len(tr) / ((tr.t.max() - tr.t.min()).days / 14), 1)})
            for jours in (7, 14):
                for mise in MISES:
                    r = fenetres(tr, jours, mise)
                    r.update({"methode": nom, "marche": s, "jours": jours, "mise": mise})
                    res.append(r)
            print(nom, s, stats[-1], flush=True)
        refs[s] = {f"{jours} j levier x{lev}": levier_simple(d, jours, lev) for jours in (7, 14) for lev in (5, 10, 20, 50)}
    sortie.write_text(json.dumps({"methodes": stats, "fenetres": res, "levier_simple": refs}, indent=1, ensure_ascii=False))

    L = ["# Labo « doubler en 14 jours » : méthodes d'influenceurs + mises, frais MoonX", "",
         "Chaque ligne : sur TOUTES les fenêtres de 14 jours depuis 2021 (un départ tous les 3 jours), % de fois où la mise "
         "est doublée / triplée / détruite (-90 % ou liquidée). Frais au marché 0,13 % aller-retour.", "",
         "## 1. Les méthodes, trade par trade (avant toute mise)", "",
         "| Méthode | Marché | Trades | Gagnants | R moyen net | Net moyen pb | Trades / 14 j |", "|---|---|---|---|---|---|---|"]
    for x in stats:
        L.append(f"| {x['methode']} | {x['marche']} | {x['trades']} | {x['gagnants_pct']} % | **{x['R_moyen_net']}** | "
                 f"{x['net_moyen_pb']} | {x['trades_par_14j']} |")
    L += ["", "## 2. Chances sur 14 jours (meilleure mise pour doubler, par méthode et marché)", "",
          "| Méthode | Marché | Mise | Doublé | Triplé | Détruit | Perte | Médiane |", "|---|---|---|---|---|---|---|---|"]
    r14 = [r for r in res if r["jours"] == 14]
    for (m, s) in sorted({(r["methode"], r["marche"]) for r in r14}):
        g = [r for r in r14 if r["methode"] == m and r["marche"] == s]
        for r in sorted(g, key=lambda r: -r["double_pct"])[:2]:
            L.append(f"| {m} | {s} | {r['mise']} | **{r['double_pct']} %** | {r['triple_pct']} % | {r['detruit_pct']} % | "
                     f"{r['perd_pct']} % | x{r['mediane']} |")
    L += ["", "## 3. Toutes les mises, 14 jours", "", "| Méthode | Marché | Mise | Doublé | Triplé | Détruit | Médiane |",
          "|---|---|---|---|---|---|---|"]
    for r in r14:
        L.append(f"| {r['methode']} | {r['marche']} | {r['mise']} | {r['double_pct']} % | {r['triple_pct']} % | "
                 f"{r['detruit_pct']} % | x{r['mediane']} |")
    L += ["", "## 4. Référence : juste acheter (ou vendre) avec un levier et attendre", "",
          "| Marché | Durée / levier | Achat : doublé / triplé / détruit | Vente : doublé / triplé / détruit |", "|---|---|---|---|"]
    for s, v in refs.items():
        for k, x in v.items():
            L.append(f"| {s} | {k} | {x['achat']['double_pct']} / {x['achat']['triple_pct']} / {x['achat']['detruit_pct']} % | "
                     f"{x['vente']['double_pct']} / {x['vente']['triple_pct']} / {x['vente']['detruit_pct']} % |")
    rapport.write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    principal()
