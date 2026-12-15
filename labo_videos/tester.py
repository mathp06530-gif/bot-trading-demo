"""Banc de test : exécute une stratégie écrite en règles (fiche Gemini) sur les bougies Binance.

Règles anti-triche :
- signal à la clôture d'une bougie, entrée à l'ouverture de la suivante ;
- si stop et objectif sont touchés dans la même bougie, on compte le stop ;
- frais MoonX : 0,05 % par côté (taker 0,04 % + glissement 0,01 %) = 0,10 % aller-retour ;
- DÉVELOPPEMENT = début des données (2018, 2020 en 5 min, 2021 en 1 min) à 2022, EXAMEN = 2023 à aujourd'hui (jamais utilisé pour choisir) ;
- témoin : la même stratégie sur des prix mélangés (5 tirages) ; une vraie règle doit faire mieux.
"""
import numpy as np
import pandas as pd

from .donnees import MARCHES, bougies
from .indicateurs import calculer

FRAIS = 0.0010
COUPURE = pd.Timestamp("2023-01-01", tz="UTC")


def _expr(df, e, cache):
    if isinstance(e, (int, float)):
        return pd.Series(float(e), df.index)
    if isinstance(e, str) and e in ("close", "open", "high", "low", "volume"):
        e = {"ind": e}
    if not isinstance(e, dict) or "ind" not in e:
        raise ValueError(f"expression illisible : {e}")
    reg = {k: v for k, v in e.items() if k not in ("ind", "decalage") and v is not None}
    cle = (e["ind"], tuple(sorted(reg.items())))
    if cle not in cache:
        cache[cle] = calculer(df, e["ind"], reg)
    return cache[cle].shift(int(e.get("decalage") or 0))


def _conditions(df, conds, cache):
    ok = pd.Series(bool(conds), df.index)
    for c in conds or []:
        a, b = _expr(df, c["a"], cache), _expr(df, c["b"], cache)
        op = c["op"]
        if op == ">":
            r = a > b
        elif op == "<":
            r = a < b
        elif op == "croise_au_dessus":
            r = (a > b) & (a.shift() <= b.shift())
        elif op == "croise_au_dessous":
            r = (a < b) & (a.shift() >= b.shift())
        else:
            raise ValueError(f"opérateur inconnu : {op}")
        ok &= r.fillna(False)
    return ok.to_numpy()


def _niveau_stop(df, s, sens, cache):
    """Distance du stop (en prix) calculée à la clôture de la bougie du signal."""
    c = df.close
    t = s.get("type")
    if t == "atr":
        d = calculer(df, "atr", {"n": s.get("n") or 14}) * float(s.get("mult") or 1.5)
    elif t == "pct":
        d = c * float(s["valeur"]) / 100
    elif t == "extreme":
        n = int(s.get("n") or 10)
        d = (c - df.low.rolling(n).min()) if sens > 0 else (df.high.rolling(n).max() - c)
    elif t == "niveau":
        d = (c - _expr(df, s["expr"], cache)) * sens
    else:
        raise ValueError(f"stop inconnu : {s}")
    return d.to_numpy()


def signaux(df, st, cache=None):
    cache = {} if cache is None else cache
    return {1: _conditions(df, st.get("achat"), cache), -1: _conditions(df, st.get("vente"), cache)}


def simuler(df, st, sig=None):
    """sig (facultatif) : signaux déjà calculés (sert à la stratégie mère qui fait voter plusieurs fiches)."""
    cache = {}
    o, h, l, c = (df[k].to_numpy() for k in ("open", "high", "low", "close"))
    sig = signaux(df, st, cache) if sig is None else sig
    sortie = {1: _conditions(df, st.get("sortie_achat"), cache) if st.get("sortie_achat") else None,
              -1: _conditions(df, st.get("sortie_vente"), cache) if st.get("sortie_vente") else None}
    dist = {s: _niveau_stop(df, st["stop"], s, cache) for s in (1, -1)}
    obj = st.get("objectif") or {"type": "aucun"}
    dmax = st.get("duree_max_bougies") or 10 ** 9
    trades = []
    n = len(c)
    candidats = np.flatnonzero(sig[1] | sig[-1])
    i, k = 0, 0
    while True:
        k += int(np.searchsorted(candidats[k:], i))
        if k >= len(candidats) or candidats[k] >= n - 2:
            break
        i = int(candidats[k])
        sens = 1 if sig[1][i] else -1
        d = dist[sens][i] if sens else np.nan
        if not (d > 0) or d > 0.5 * c[i]:
            i += 1
            continue
        e = o[i + 1]
        stop = e - sens * d
        if obj["type"] == "rr":
            cible = e + sens * d * float(obj["valeur"])
        elif obj["type"] == "pct":
            cible = e * (1 + sens * float(obj["valeur"]) / 100)
        else:
            cible = None
        j = i + 1
        while True:
            touche_stop = l[j] <= stop if sens > 0 else h[j] >= stop
            touche_cible = cible is not None and (h[j] >= cible if sens > 0 else l[j] <= cible)
            if touche_stop:
                x = o[j] if (sens > 0 and o[j] < stop) or (sens < 0 and o[j] > stop) else stop
                break
            if touche_cible:
                x = cible
                break
            if (sortie[sens] is not None and sortie[sens][j]) or j - i >= dmax or j == n - 1:
                x = c[j]
                break
            j += 1
        r = sens * (x - e) / e - FRAIS
        trades.append((df.index[i + 1], r, r * e / d))
        i = j + 1 if j > i else i + 1
    return pd.DataFrame(trades, columns=["date", "rendement", "R"])


def melanger(df, graine):
    """Prix mélangés : on garde la taille de chaque bougie mais on mélange leur ordre."""
    rng = np.random.default_rng(graine)
    pc = df.close.shift().bfill()
    rel = np.column_stack([df.open / pc, df.high / df.open, df.low / df.open, df.close / df.open])
    rel = rel[rng.permutation(len(rel))]
    c = df.close.iloc[0] * np.cumprod(rel[:, 0] * rel[:, 3])
    o = c / rel[:, 3]
    out = pd.DataFrame({"open": o, "high": o * rel[:, 1], "low": o * rel[:, 2], "close": c,
                        "volume": df.volume.to_numpy()[rng.permutation(len(rel))]}, index=df.index)
    return out


def _resume(t):
    if not len(t):
        return {"trades": 0, "moy_pct": 0.0, "moy_sans_top5_pct": 0.0, "gagnants_pct": 0.0, "total_R": 0.0}
    r = t.rendement.sort_values()
    sans_top = r.iloc[: max(1, int(len(r) * 0.95))]  # sans les 5 % meilleurs trades (un coup de chance ne compte pas)
    return {"trades": int(len(t)), "moy_pct": round(100 * t.rendement.mean(), 3),
            "moy_sans_top5_pct": round(100 * sans_top.mean(), 3),
            "gagnants_pct": round(100 * (t.rendement > 0).mean(), 1), "total_R": round(t.R.sum(), 1)}


def evaluer(st, marches=MARCHES, temoins=5):
    unite = st.get("unite_de_temps") if st.get("unite_de_temps") in ("1m", "5m", "15m", "30m", "1h", "4h", "1d") else "4h"
    par_marche, dev, exa, mel = {}, [], [], []
    for m in marches:
        df = bougies(m, unite)
        t = simuler(df, st)
        td, te = t[t.date < COUPURE], t[t.date >= COUPURE]
        dev.append(td)
        exa.append(te)
        par_marche[m] = {"dev": _resume(td), "examen": _resume(te)}
        dfd = df[df.index < COUPURE]
        for g in range(temoins):
            mel.append(simuler(melanger(dfd, g), st))
    D, E, M = (pd.concat(x) if x else pd.DataFrame(columns=["date", "rendement", "R"]) for x in (dev, exa, mel))
    rd, re_, rm = _resume(D), _resume(E), _resume(M)
    pos_dev = int(sum(v["dev"]["moy_pct"] > 0 for v in par_marche.values()))
    pos_exa = int(sum(v["examen"]["moy_pct"] > 0 for v in par_marche.values()))
    tient_dev = rd["trades"] >= 30 and rd["moy_pct"] > 0 and pos_dev >= 3 and rd["moy_pct"] > rm["moy_pct"]
    confirme = tient_dev and re_["trades"] >= 15 and re_["moy_pct"] > 0 and pos_exa >= 3
    return {"unite": unite, "developpement_2018_2022": rd, "examen_2023_2026": re_,
            "prix_melanges_2018_2022": rm, "marches_positifs_dev": pos_dev, "marches_positifs_examen": pos_exa,
            "par_marche": par_marche,
            "verdict": "CONFIRMÉE" if confirme else "tient en dev, rate l'examen" if tient_dev else "rejetée"}
