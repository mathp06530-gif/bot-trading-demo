"""LABO « UNE HEURE MAX » (2/12/2026, demande de Mathis : chercher sur le web une stratégie avec des trades
d'une heure maximum qui a des PREUVES, puis la vérifier sur nos vraies données).

Aucun ordre : labo seulement. Chaque piste vient d'une étude publiée ; ses réglages sont ceux de l'étude
(on ne cherche PAS les meilleurs réglages, pour ne pas se mentir). Chaque trade dure 1 heure (ou moins).

Pistes testées (source -> règle) :
  1. Dérive de nuit (Boyarchenko, Larsen, Whelan, New York Fed) : acheter les indices US de 2 h à 3 h (heure de
     New York) = ouverture de l'Europe. Variante : seulement après une journée US en baisse.
  2. Fixing de Londres (Krohn, Mueller, Whelan) : le dollar monte dans l'heure AVANT le fixing de 16 h Londres et
     redescend APRÈS.
  3. Fixing de Tokyo (même étude) : le dollar monte avant 9 h 55 Tokyo et redescend après.
  4. Momentum de fin de séance (Gao et al. ; Baltussen et al.) : la dernière heure va dans le sens de la journée.
     Variante « grosse journée » (> 1 %), là où l'effet est le plus fort selon Baltussen.
  5. Bitcoin 22 h UTC (Padyšák et Vojtko, Quantpedia) : acheter BTC à 22 h UTC (version 1 h).
  6. Or « en chapeau » (Donati et Jung, CBS) : l'or monte à l'ouverture de Shanghai, baisse au fixing de Londres.
  7. Retournement après une ouverture violente (Grant, Wolf, Yu) : si la 1re demi-heure bouge plus que
     d'habitude, on joue le retour pendant 1 h (bougies 15 min, depuis 2024 seulement).

Anti-triche :
  - prix acheteur ET vendeur Capital.com : achat au prix ask, vente au prix bid -> le vrai spread est payé ;
  - aucun réglage optimisé ; jugé sur 3 périodes séparées (avant 2021 / 2021-2023 / 2024-2026) ;
  - « prix mélangés » : 1 000 tirages d'heures au hasard sur le même marché, mêmes sens -> la vraie règle doit
    faire mieux que le hasard (valeur p) ;
  - jamais de frais de nuit : tout est fermé dans l'heure.

Usage : python labo_heure/labo.py <dossier_prix> <rapport.md> <resultats.json>
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RNG = np.random.default_rng(42)
PERIODES = [("avant 2021", None, "2021-01-01"), ("2021-2023", "2021-01-01", "2024-01-01"), ("2024-2026", "2024-01-01", None)]
INDICES_US = ["US500", "US100", "US30"]
PAIRES_USD_DEVANT = ["USDJPY", "USDCHF", "USDCAD"]  # acheter la paire = acheter le dollar
PAIRES_USD_DERRIERE = ["EURUSD", "GBPUSD", "AUDUSD", "NZDUSD"]  # vendre la paire = acheter le dollar


def lire(dossier: Path, epic: str, unite: str):
    f = dossier / f"{epic}_{unite}.csv"
    if not f.exists():
        return None
    d = pd.read_csv(f)
    d["date"] = pd.to_datetime(d.date, utc=True)
    d = d.dropna(subset=["close_bid"]).set_index("date").sort_index()
    d = d[~d.index.duplicated()]
    ecart = (d.close_ask - d.close_bid).median()
    if not ecart == ecart:
        return None
    for x in ("open", "high", "low", "close"):
        d[f"{x}_ask"] = d[f"{x}_ask"].fillna(d[f"{x}_bid"] + ecart)
    d = d.astype(float)
    d["mid_o"] = (d.open_bid + d.open_ask) / 2
    d["mid_c"] = (d.close_bid + d.close_ask) / 2
    return d


def local(d, tz):
    t = d.index.tz_convert(tz)
    return pd.Series(t.hour, index=d.index), pd.Series(t.date, index=d.index)


# --------------------------------------------------------------------------- moteur
def trades(d, entrees, minutes_bougie, nb_bougies):
    """entrees : liste (horodatage de la bougie d'entrée, sens +1/-1). Entrée à l'ouverture, sortie à la clôture
    de la nb_bougies-ième bougie (doit être contiguë). Renvoie un DataFrame des trades."""
    idx = d.index
    pos = pd.Series(np.arange(len(d)), index=idx)
    lignes = []
    for t, s in entrees:
        if t not in pos.index:
            continue
        i = pos[t]
        j = i + nb_bougies - 1
        if j >= len(d) or (idx[j] - idx[i]) != pd.Timedelta(minutes=minutes_bougie * (nb_bougies - 1)):
            continue
        e, x = d.iloc[i], d.iloc[j]
        if s > 0:
            net = x.close_bid / e.open_ask - 1
        else:
            net = 1 - x.close_ask / e.open_bid
        brut = s * (x.mid_c / e.mid_o - 1)
        lignes.append((t, s, net * 1e4, brut * 1e4, i))
    return pd.DataFrame(lignes, columns=["t", "sens", "net_pb", "brut_pb", "i"])


def hasard(d, tr, nb_bougies, n_tirages=1000):
    """Valeur p : part des tirages d'heures au hasard (même marché, mêmes sens) dont le gain brut moyen est
    >= celui de la vraie règle."""
    if len(tr) < 10:
        return None
    r = (d.mid_c.shift(-(nb_bougies - 1)) / d.mid_o - 1).to_numpy() * 1e4
    ok = np.where(np.isfinite(r))[0]
    sens = tr.sens.to_numpy()
    vrai = tr.brut_pb.mean()
    moy = np.array([(r[RNG.choice(ok, len(sens))] * sens).mean() for _ in range(n_tirages)])
    return float((moy >= vrai).mean())


def resume(tr):
    if len(tr) == 0:
        return {"n": 0}
    x = tr.net_pb
    out = {"n": int(len(x)), "gagnants_pct": round(100 * (x > 0).mean(), 1), "net_pb": round(x.mean(), 2),
           "brut_pb": round(tr.brut_pb.mean(), 2), "spread_pb": round((tr.brut_pb - x).mean(), 2),
           "t_net": round(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))), 2) if len(x) > 2 and x.std() > 0 else 0,
           "net_pct_an": round(x.sum() / 100 / max((tr.t.max() - tr.t.min()).days / 365.25, 0.1), 1)}
    for nom, a, b in PERIODES:
        m = pd.Series(True, index=tr.index)
        if a:
            m &= tr.t >= pd.Timestamp(a, tz="UTC")
        if b:
            m &= tr.t < pd.Timestamp(b, tz="UTC")
        s = tr[m]
        out[nom] = {"n": int(len(s)), "net_pb": round(s.net_pb.mean(), 2) if len(s) else None,
                    "brut_pb": round(s.brut_pb.mean(), 2) if len(s) else None}
    return out


def verdict(r, p):
    if r.get("n", 0) < 30 or p is None:
        return "trop peu"
    per = [r[nom] for nom, _, _ in PERIODES if r[nom]["n"] >= 30]
    nets = [x["net_pb"] for x in per]
    if r["net_pb"] > 0 and r["t_net"] >= 2 and p < 0.01 and all(v > 0 for v in nets) and len(nets) >= 2:
        return "SOLIDE"
    if r["net_pb"] > 0 and p < 0.05 and nets and nets[-1] > 0:
        return "PISTE"
    if r["brut_pb"] > 0 and p < 0.05:
        return "réel avant frais, mangé par le spread"
    return "non"


# --------------------------------------------------------------------------- les règles (réglages de l'étude)
def heure_fixe(d, tz, heure, sens, filtre=None):
    h, _ = local(d, tz)
    m = h == heure
    if filtre is not None:
        m &= filtre.reindex(d.index).fillna(False).astype(bool)
    return [(t, sens) for t in d.index[m]]


def derive_nuit(d, apres_baisse=False):
    h, jour = local(d, "America/New_York")
    clot = d.close_bid[h == 15].groupby(jour[h == 15]).last()  # clôture 16 h New York
    prec = clot.diff()  # variation du jour (clôture - clôture de la veille)
    filtre = None
    if apres_baisse:
        # entrée à 2 h le jour J : la dernière séance finie est J-1 (jours de bourse)
        baisse = {}
        dates = list(clot.index)
        for k in range(1, len(dates)):
            baisse[dates[k]] = prec.iloc[k] < 0
        # pour une entrée le jour J à 2 h, on regarde la séance de la veille de bourse (J-1)
        m2 = h == 2
        filtre = pd.Series(False, index=d.index)
        filtre[m2] = [bool(baisse.get(_veille(j, dates), False)) for j in jour[m2]]
    return heure_fixe(d, "America/New_York", 2, +1, filtre)


def _veille(j, dates):
    k = np.searchsorted(np.array(dates, dtype=object), j)
    return dates[k - 1] if k >= 1 else None


def momentum_fin(d, tz, heure_derniere, seuil=0.0):
    """Sens de la dernière heure = signe de (clôture de l'avant-dernière heure - clôture de la veille)."""
    h, jour = local(d, tz)
    fin = d.close_bid[h == heure_derniere].groupby(jour[h == heure_derniere]).last()
    avant = d.mid_c[h == heure_derniere - 1].groupby(jour[h == heure_derniere - 1]).last()
    out = []
    jours = list(fin.index)
    for k in range(1, len(jours)):
        j, jv = jours[k], jours[k - 1]
        if j not in avant.index:
            continue
        r = avant[j] / fin[jv] - 1
        if abs(r) <= seuil:
            continue
        ts = d.index[(h == heure_derniere) & (jour == j)]
        if len(ts):
            out.append((ts[0], 1 if r > 0 else -1))
    return out


def adaptatif(d, entrees, fenetre=120):
    """Suit le momentum OU le retournement : garde le sens qui a gagné (brut) sur les `fenetre` derniers signaux
    déjà terminés (aucune triche : seulement le passé)."""
    r = (d.mid_c / d.mid_o - 1)
    gains = [s * r.get(t, np.nan) for t, s in entrees]
    out = []
    for k, (t, s) in enumerate(entrees):
        passe = np.array(gains[max(0, k - fenetre):k], dtype=float)
        passe = passe[np.isfinite(passe)]
        if len(passe) < fenetre // 2:
            continue
        out.append((t, s if passe.mean() > 0 else -s))
    return out


def retournement_ouverture(d15, tz, h_ouv, m_ouv):
    """Bougies 15 min. Mouvement de la 1re demi-heure ; s'il dépasse son écart-type des 20 derniers jours, on joue
    le retour pendant 1 h (4 bougies)."""
    t = d15.index.tz_convert(tz)
    m = (t.hour == h_ouv) & (t.minute == m_ouv)
    ouv = d15.index[m]
    pos = pd.Series(np.arange(len(d15)), index=d15.index)
    mvts = []
    for t0 in ouv:
        i = pos[t0]
        if i + 2 >= len(d15) or d15.index[i + 2] - t0 != pd.Timedelta(minutes=30):
            continue
        mvts.append((d15.index[i + 2], d15.mid_c.iloc[i + 1] / d15.mid_o.iloc[i] - 1))
    s = pd.Series(dict(mvts))
    et = s.rolling(20).std().shift(1)
    return [(t, -1 if r > 0 else 1) for t, r in s.items() if et.get(t) == et.get(t) and abs(r) > et[t]]


def regles(dossier):
    """Renvoie [(piste, marché, entrées, minutes_bougie, nb_bougies, données)]."""
    out = []
    H = {}

    def h(e):
        if e not in H:
            H[e] = lire(dossier, e, "HOUR")
        return H[e]

    for e in INDICES_US:
        d = h(e)
        if d is None:
            continue
        out.append(("1. Dérive de nuit 2h-3h NY (achat)", e, derive_nuit(d), 60, 1, d))
        out.append(("1b. Dérive de nuit, après une baisse US", e, derive_nuit(d, True), 60, 1, d))
        out.append(("4. Momentum dernière heure US", e, momentum_fin(d, "America/New_York", 15), 60, 1, d))
        out.append(("4b. Momentum dernière heure US, journée > 1 %", e, momentum_fin(d, "America/New_York", 15, 0.01), 60, 1, d))
        out.append(("4e. Dernière heure US ADAPTATIVE (suit ce qui marche)", e, adaptatif(d, momentum_fin(d, "America/New_York", 15)), 60, 1, d))
        out.append(("4f. Dernière heure US ADAPTATIVE, journée > 1 %", e, adaptatif(d, momentum_fin(d, "America/New_York", 15, 0.01), 60), 60, 1, d))
    for e in ["DE40", "UK100"]:
        d = h(e)
        if d is None:
            continue
        tz, hd = ("Europe/Berlin", 16) if e == "DE40" else ("Europe/London", 15)
        out.append(("4c. Momentum dernière heure Europe", e, momentum_fin(d, tz, hd), 60, 1, d))
        out.append(("4d. Momentum dernière heure Europe, journée > 1 %", e, momentum_fin(d, tz, hd, 0.01), 60, 1, d))
        out.append(("4g. Dernière heure Europe ADAPTATIVE", e, adaptatif(d, momentum_fin(d, tz, hd)), 60, 1, d))
        out.append(("1c. Ouverture Europe 8h-9h Paris (achat)", e, heure_fixe(d, "Europe/Paris", 8, +1), 60, 1, d))
    for e in PAIRES_USD_DEVANT + PAIRES_USD_DERRIERE:
        d = h(e)
        if d is None:
            continue
        s = 1 if e in PAIRES_USD_DEVANT else -1  # sens qui ACHÈTE le dollar
        out.append(("2a. Fixing Londres : dollar acheté 15h-16h Londres", e, heure_fixe(d, "Europe/London", 15, s), 60, 1, d))
        out.append(("2b. Fixing Londres : dollar vendu 16h-17h Londres", e, heure_fixe(d, "Europe/London", 16, -s), 60, 1, d))
        out.append(("3a. Fixing Tokyo : dollar acheté 9h-10h Tokyo", e, heure_fixe(d, "Asia/Tokyo", 9, s), 60, 1, d))
        out.append(("3b. Fixing Tokyo : dollar vendu 10h-11h Tokyo", e, heure_fixe(d, "Asia/Tokyo", 10, -s), 60, 1, d))
    for e in ["BTCUSD", "ETHUSD"]:
        d = h(e)
        if d is not None:
            out.append(("5. Crypto 22h-23h UTC (achat)", e, heure_fixe(d, "UTC", 22, +1), 60, 1, d))
    for e in ["GOLD", "SILVER"]:
        d = h(e)
        if d is None:
            continue
        out.append(("6a. Or : achat 9h-10h Shanghai", e, heure_fixe(d, "Asia/Shanghai", 9, +1), 60, 1, d))
        out.append(("6b. Or : vente 15h-16h Londres (fixing PM)", e, heure_fixe(d, "Europe/London", 15, -1), 60, 1, d))
        out.append(("6c. Or : vente 10h-11h Londres (fixing AM)", e, heure_fixe(d, "Europe/London", 10, -1), 60, 1, d))
    for e, tz, ho, mo in [("US500", "America/New_York", 9, 30), ("US100", "America/New_York", 9, 30),
                          ("US30", "America/New_York", 9, 30), ("DE40", "Europe/Berlin", 9, 0)]:
        d15 = lire(dossier, e, "MINUTE_15")
        if d15 is not None:
            out.append(("7. Retournement après ouverture violente", e, retournement_ouverture(d15, tz, ho, mo), 15, 4, d15))
    return out


def principal():
    dossier, rapport, sortie = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    res = []
    for piste, epic, entrees, mb, nb, d in regles(dossier):
        tr = trades(d, entrees, mb, nb)
        r = resume(tr)
        p = hasard(d, tr, nb)
        r.update({"piste": piste, "marche": epic, "p_hasard": p, "verdict": verdict(r, p),
                  "debut": str(d.index[0].date()), "fin": str(d.index[-1].date())})
        res.append(r)
        print(piste, epic, r.get("n"), r.get("net_pb"), r.get("brut_pb"), p, r["verdict"], flush=True)
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(json.dumps(res, indent=1, ensure_ascii=False, default=str))
    L = ["# Labo « une heure max » : pistes des études publiées, vérifiées sur Capital.com", "",
         "Chaque trade dure 1 h. pb = points de base (1 pb = 0,01 %). « net » = après le vrai spread Capital.com.",
         "p hasard = part des tirages d'heures au hasard qui font aussi bien (petit = mieux ; < 0,05 = pas le hasard).", "",
         "| Piste | Marché | Trades | Gagnants | Brut pb | Spread pb | NET pb | t | avant 2021 | 2021-23 | 2024-26 | p hasard | Verdict |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in res:
        if not r.get("n"):
            L.append(f"| {r['piste']} | {r['marche']} | 0 | | | | | | | | | | pas de données |")
            continue
        per = " | ".join(f"{r[n]['net_pb']} ({r[n]['n']})" if r[n]["n"] else "-" for n, _, _ in PERIODES)
        L.append(f"| {r['piste']} | {r['marche']} | {r['n']} | {r['gagnants_pct']} % | {r['brut_pb']} | {r['spread_pb']} | "
                 f"**{r['net_pb']}** | {r['t_net']} | {per} | {r['p_hasard']} | {r['verdict']} |")
    L += ["", "Données : " + ", ".join(sorted({f"{r['marche']} {r['debut']}→{r['fin']}" for r in res}))]
    rapport.write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    principal()
