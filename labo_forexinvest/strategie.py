"""Stratégie « 87 % de WIN RATE (copie/colle) » de la chaîne YouTube Forex Invest (vidéo 6KR4Zge0MaY),
recopiée règle par règle (13/12/2026, demande de Mathis). Labo seulement : aucun ordre.

Ce que dit et montre la vidéo (voix + écrans TradingView) :
  marchés montrés : GBP/USD (exemple vendeur, 27/12/2024) et EUR/USD (exemple acheteur, 20/12/2024), FXCM ;
  « utilisable sur tous les marchés ». Unités : 30 min pour la tendance et les zones, 5 min pour voir la
  liquidité, 1 min pour l'entrée. Aucun horaire donné.
  1. Tendance (30 min) : haussière = plus hauts de plus en plus hauts ; baissière = on a cassé le dernier bas.
     Range -> pas de trade. On trade toujours la continuation (acheter en hausse, vendre en baisse).
  2. Zone de liquidité : EQH / EQL (hauts ou bas égaux), supports, résistances. « Si on n'a pas de liquidité,
     ça ne sert à rien de rentrer. » Le prix doit venir la prendre avant d'entrer dans la zone.
  3. Supply (tendance baissière) / demand (haussière) en 30 min : « la dernière mèche du mouvement ».
     Initiale = l'origine du mouvement ; intermédiaires = les mèches suivantes. « On peut trader toutes les supply. »
  4. Le prix revient dans la zone -> passer en 1 min -> attendre un BOS (cassure de structure 1 min) -> entrer.
  Stop : au-dessus de la dernière structure 1 min (« mouvement de liquidation », conseillé) ou au-dessus de la
  zone (variante « plus sûre »). Objectif : le bas (ou le haut) de la structure 30 min ; minimum 1 pour 3.

Traduction en règles mesurables (tout ce que la vidéo ne chiffre pas est écrit ici, fixé AVANT le test) :
  - points hauts/bas = fractales à K bougies de chaque côté (30 min : K=2 ; 5 min : K=2 ; 1 min : K=2) ;
  - tendance = sens de la dernière cassure (clôture 30 min au-delà du dernier point haut/bas confirmé) ;
  - zone initiale = mèche de la bougie 30 min la plus extrême entre le point cassé et la cassure ;
    zones intermédiaires = mèche de chaque nouveau point haut (baisse) / bas (hausse) confirmé dans la tendance ;
    mèche trop fine -> épaisseur minimale 0,25 ATR(30 min) ; zone supprimée si une clôture 30 min la traverse,
    si la tendance s'inverse, ou après un essai (une seule entrée par zone) ;
  - liquidité = au moins 2 points hauts 5 min « égaux » (écart < 0,15 ATR 30 min) formés après la zone, sous la
    supply (au-dessus de la demand), donc forcément pris quand le prix entre dans la zone (variante : 1 seul
    point 5 min suffit = simple résistance/support) ;
  - BOS 1 min = clôture 1 min sous le dernier point bas 1 min confirmé (au-dessus du dernier point haut pour un
    achat), dans les 8 h après l'entrée dans la zone ; entrée au prix de clôture de cette minute ;
  - stop = plus haut (plus bas) atteint depuis l'entrée dans la zone + spread (variante : bord de la zone) ;
  - objectif = plus bas (plus haut) de la structure 30 min depuis le début de la tendance ; trade pris
    seulement si gain possible >= 3 x risque (« minimum 1 pour 3 ») ; 1 trade à la fois par marché ;
  - frais : spread Capital.com payé à l'entrée et à la sortie + 0,2 pip de glissement sur les stops ;
    si stop et objectif touchés dans la même minute -> on compte le stop ; sortie forcée après 5 jours.
"""
import numpy as np
import pandas as pd

PIP = 0.0001


def fractales(h, l, k):
    """Indices des points hauts/bas confirmés (confirmés k bougies plus tard)."""
    hs, ls = pd.Series(h), pd.Series(l)
    avant_h = hs.shift(1).rolling(k).max().values
    apres_h = hs[::-1].shift(1).rolling(k).max()[::-1].values
    avant_l = ls.shift(1).rolling(k).min().values
    apres_l = ls[::-1].shift(1).rolling(k).min()[::-1].values
    sh = (h > avant_h) & (h >= apres_h)
    sl = (l < avant_l) & (l <= apres_l)
    return sh, sl


def reechantillonner(m1, regle):
    r = m1.resample(regle, label="left", closed="left").agg({"o": "first", "h": "max", "l": "min", "c": "last"})
    return r.dropna()


def backtest(m1, spread, variante_stop="structure", liquidite="egale", rr_min=3.0, k30=2, k5=2, k1=2):
    """m1 : DataFrame 1 min (prix acheteur/bid) index UTC, colonnes o h l c. Renvoie la liste des trades."""
    t1 = m1.index.values.astype("datetime64[m]").astype(np.int64)
    h1, l1, c1 = m1.h.values, m1.l.values, m1.c.values
    b30 = reechantillonner(m1, "30min")
    b5 = reechantillonner(m1, "5min")
    o, h, l, c = (b30[x].values for x in "ohlc")
    t30 = b30.index.values.astype("datetime64[m]").astype(np.int64)
    tr = np.maximum(h[1:], c[:-1]) - np.minimum(l[1:], c[:-1])
    atr = np.r_[np.nan, pd.Series(tr).rolling(14).mean().values]
    sh30, sl30 = fractales(h, l, k30)
    h5, l5 = b5.h.values, b5.l.values
    t5 = b5.index.values.astype("datetime64[m]").astype(np.int64)
    sh5, sl5 = fractales(h5, l5, k5)
    i_sh5 = np.where(sh5)[0]
    i_sl5 = np.where(sl5)[0]
    sh1, sl1 = fractales(h1, l1, k1)
    # dernier point bas / haut 1 min CONFIRMÉ à chaque minute (confirmé k1 minutes après)
    idx = np.arange(len(h1))
    dern_sl1 = pd.Series(np.where(sl1, idx, np.nan)).shift(k1).ffill().values
    dern_sh1 = pd.Series(np.where(sh1, idx, np.nan)).shift(k1).ffill().values

    trades = []
    tendance = 0
    dsh = dsl = None  # (indice, prix) du dernier point haut/bas 30 min confirmé non cassé
    debut_tend = None
    zones = []  # dicts : sens, bas, haut, cree (minute), cree_i
    libre_a = 0  # minute (indice 1 min) à partir de laquelle on peut retrader
    pos1 = np.searchsorted(t1, t30)  # indice 1 min de début de chaque bougie 30 min

    for j in range(len(c)):
        # --- 1) la bougie j est en cours : regarde si une zone est touchée (avec les infos d'avant j) ---
        if zones and not np.isnan(atr[j - 1] if j else np.nan):
            for z in list(zones):
                touche = (h[j] >= z["bas"]) if z["sens"] < 0 else (l[j] <= z["haut"])
                if not touche:
                    continue
                zones.remove(z)  # une seule tentative par zone
                if pos1[j] < libre_a:
                    continue
                r = essai_entree(z, j, pos1, t1, h1, l1, c1, t5, h5, l5, i_sh5, i_sl5, dern_sl1, dern_sh1,
                                 spread, variante_stop, liquidite, rr_min, atr[j - 1], h, l, t30, debut_tend)
                if r:
                    trades.append(r)
                    libre_a = r["i_sortie"] + 1
        # --- 2) clôture de j : structure, tendance, zones ---
        if j >= 2 * k30 and sh30[j - k30]:
            dsh = (j - k30, h[j - k30])
            if tendance < 0 and not np.isnan(atr[j]):
                zones.append(zone(-1, j - k30, o, h, l, c, atr[j], t30[j]))
        if j >= 2 * k30 and sl30[j - k30]:
            dsl = (j - k30, l[j - k30])
            if tendance > 0 and not np.isnan(atr[j]):
                zones.append(zone(1, j - k30, o, h, l, c, atr[j], t30[j]))
        if dsl and c[j] < dsl[1]:
            if tendance >= 0 and not np.isnan(atr[j]):
                tendance, debut_tend = -1, dsl[0]
                orig = dsl[0] + int(np.argmax(h[dsl[0]:j + 1]))
                zones = [zone(-1, orig, o, h, l, c, atr[j], t30[j])]
            dsl = None
        if dsh and c[j] > dsh[1]:
            if tendance <= 0 and not np.isnan(atr[j]):
                tendance, debut_tend = 1, dsh[0]
                orig = dsh[0] + int(np.argmin(l[dsh[0]:j + 1]))
                zones = [zone(1, orig, o, h, l, c, atr[j], t30[j])]
            dsh = None
        zones = [z for z in zones if not (z["sens"] < 0 and c[j] > z["haut"]) and not (z["sens"] > 0 and c[j] < z["bas"])]
    return trades


def zone(sens, i, o, h, l, c, a, cree):
    ep = 0.25 * a
    if sens < 0:  # supply = mèche haute
        haut = h[i]
        bas = min(max(o[i], c[i]), haut - ep)
    else:  # demand = mèche basse
        bas = l[i]
        haut = max(min(o[i], c[i]), bas + ep)
    return {"sens": sens, "bas": bas, "haut": haut, "cree": cree, "i30": i}


def essai_entree(z, j, pos1, t1, h1, l1, c1, t5, h5, l5, i_sh5, i_sl5, dern_sl1, dern_sh1, spread,
                 variante_stop, liquidite, rr_min, a, h, l, t30, debut_tend):
    s = z["sens"]
    d = pos1[j]
    f = pos1[j + 1] if j + 1 < len(pos1) else len(t1)
    # minute exacte du contact
    seg = np.where(h1[d:f] >= z["bas"])[0] if s < 0 else np.where(l1[d:f] <= z["haut"])[0]
    if not len(seg):
        return None
    m = d + seg[0]
    # liquidité : points 5 min formés après la création de la zone, confirmés avant le contact, côté prix
    tol = 0.15 * a
    if s < 0:
        cand = i_sh5[(t5[i_sh5] >= z["cree"]) & (t5[i_sh5] + 5 * 3 <= t1[m])]
        px = h5[cand]
        px = px[px < z["bas"]]
    else:
        cand = i_sl5[(t5[i_sl5] >= z["cree"]) & (t5[i_sl5] + 5 * 3 <= t1[m])]
        px = l5[cand]
        px = px[px > z["haut"]]
    if liquidite == "egale":
        ok = len(px) >= 2 and np.min(np.diff(np.sort(px))) < tol
    else:
        ok = len(px) >= 1
    if not ok:
        return None
    # objectif = extrême de la structure 30 min depuis le début de la tendance (bougies déjà closes)
    tp = l[debut_tend:j].min() if s < 0 else h[debut_tend:j].max()
    fin = min(len(t1), np.searchsorted(t1, t1[m] + 8 * 60))
    extreme = h1[m] if s < 0 else l1[m]
    for e in range(m, fin):
        extreme = max(extreme, h1[e]) if s < 0 else min(extreme, l1[e])
        if s < 0 and c1[e] > z["haut"]:
            return None  # zone traversée : supply cassée
        if s > 0 and c1[e] < z["bas"]:
            return None
        ref = dern_sl1[e] if s < 0 else dern_sh1[e]
        if np.isnan(ref):
            continue
        ref = int(ref)
        if ref < m - 30:  # la structure 1 min doit être celle de la réaction dans la zone
            continue
        if (s < 0 and c1[e] < l1[ref]) or (s > 0 and c1[e] > h1[ref]):
            # BOS 1 min -> entrée
            if s < 0:
                entree = c1[e]  # vente au bid
                stop = (extreme if variante_stop == "structure" else z["haut"]) + spread
                risque = stop - entree
                gain = entree - (tp + spread)
            else:
                entree = c1[e] + spread  # achat à l'ask
                stop = (extreme if variante_stop == "structure" else z["bas"]) - spread
                risque = entree - stop
                gain = tp - entree
            if risque <= 0 or gain < rr_min * risque:
                return None
            return simuler(s, e, entree, stop, tp, risque, t1, h1, l1, c1, spread)
    return None


def simuler(s, e, entree, stop, tp, risque, t1, h1, l1, c1, spread):
    glis = 0.2 * PIP
    fin = min(len(t1), np.searchsorted(t1, t1[e] + 5 * 1440))
    for x in range(e + 1, fin):
        if s < 0:
            hs = h1[x] + spread >= stop
            ht = l1[x] + spread <= tp
            if hs:
                sortie = max(stop, c1[x - 1] + spread) + glis  # écart d'ouverture : pire prix
                return fiche(s, e, x, entree, sortie, risque, t1, "stop")
            if ht:
                return fiche(s, e, x, entree, tp, risque, t1, "objectif")
        else:
            hs = l1[x] <= stop
            ht = h1[x] >= tp
            if hs:
                sortie = min(stop, c1[x - 1]) - glis
                return fiche(s, e, x, entree, sortie, risque, t1, "stop")
            if ht:
                return fiche(s, e, x, entree, tp, risque, t1, "objectif")
    x = fin - 1
    sortie = c1[x] + spread if s < 0 else c1[x]
    return fiche(s, e, x, entree, sortie, risque, t1, "temps")


def fiche(s, e, x, entree, sortie, risque, t1, motif):
    pnl = (entree - sortie) if s < 0 else (sortie - entree)
    return {"sens": "vente" if s < 0 else "achat", "entree_t": str(np.datetime64(int(t1[e]), "m")),
            "sortie_t": str(np.datetime64(int(t1[x]), "m")), "i_sortie": x, "entree": float(entree),
            "sortie": float(sortie), "R": float(pnl / risque), "pct": float(pnl / entree * 100),
            "risque_pips": float(risque / PIP), "motif": motif}
