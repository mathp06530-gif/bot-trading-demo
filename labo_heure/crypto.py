"""LABO CRYPTO « TRÈS COURT » AVEC LES FRAIS MoonX / BYDFi (2/12/2026, demande de Mathis).

Aucun ordre. Bougies 5 min des futures perpétuels USDT (données publiques Binance, les plus longues et gratuites ;
le prix des perpétuels est quasi le même d'une plateforme à l'autre). Frais BYDFi (Coin Bureau 01/2026, FXEmpire) :
  - ordre au marché (taker) : 0,06 % par côté -> 12 pb aller-retour (+ ~1 pb de glissement) = 13 pb ;
  - ordre limite (maker)    : 0,02 % par côté -> 4 pb aller-retour (si l'ordre est rempli, pas garanti).
Le financement (toutes les 8 h) n'est payé que si on tient la position au moment du financement : compté quand
c'est le cas (piste 3).

Pistes (sources) :
  1. Momentum de fin de journée crypto (Shen, Urquhart, Wang 2022 « Bitcoin intraday time-series momentum ») :
     la dernière demi-heure UTC suit le sens de la journée. 1b : signal = 1re demi-heure.
  2. Excès de 5 min (Riksbank WP 413 ; « asymmetric mean reversion ») : une bougie 5 min > 4 écarts-types
     -> on joue le retour pendant 1 h. 2b : on suit le mouvement (contrôle).
  3. Financement : l'heure avant le financement (0 h, 8 h, 16 h UTC), contre le côté qui paie.
  4. 22 h-23 h UTC achat (Quantpedia).
  5. Ouverture de Wall Street (9 h 30 New York) : sens choisi sur la 1re période, jugé sur les 2 suivantes.
Jugé sur 3 périodes (avant 2023 / 2023-2024 / 2025-2026) + 1 000 tirages au hasard (mêmes durées, mêmes sens).

Usage : python labo_heure/crypto.py <dossier_binance> <rapport.md> <resultats.json>
"""
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

RNG = np.random.default_rng(7)
SYMBOLES = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "DOGEUSDT"]
TAKER_PB, MAKER_PB = 13.0, 4.0
PERIODES = [("avant 2023", None, "2023-01-01"), ("2023-2024", "2023-01-01", "2025-01-01"), ("2025-2026", "2025-01-01", None)]


def lire_zips(dossier: Path, motif: str, colonnes):
    morceaux = []
    for f in sorted(dossier.glob(motif)):
        try:
            with zipfile.ZipFile(f) as z:
                brut = z.read(z.namelist()[0])
        except Exception:
            continue
        d = pd.read_csv(io.BytesIO(brut), header=None)
        if not str(d.iloc[0, 0]).replace(".", "").isdigit():
            d = d.iloc[1:]
        d = d.iloc[:, :len(colonnes)]
        d.columns = colonnes
        morceaux.append(d)
    if not morceaux:
        return None
    return pd.concat(morceaux)


def bougies(dossier, s):
    d = lire_zips(dossier, f"{s}-5m-*.zip", ["t", "open", "high", "low", "close", "volume", "tc", "qv", "nb", "achat"])
    if d is None:
        return None
    t = d.t.astype("int64")
    t = np.where(t > 1e14, t // 1000, t)
    d.index = pd.to_datetime(t, unit="ms", utc=True)
    d = d[["open", "high", "low", "close", "volume", "achat"]].astype(float).sort_index()
    return d[~d.index.duplicated()]


def financement(dossier, s):
    d = lire_zips(dossier, f"{s}-fundingRate-*.zip", ["t", "intervalle", "taux"])
    if d is None:
        return None
    d.index = pd.to_datetime(d.t.astype("int64"), unit="ms", utc=True)
    return d.taux.astype(float).sort_index()


# --------------------------------------------------------------------------- moteur
def trades(d, entrees, nb):
    """Entrée à l'ouverture de la bougie t, sortie à la clôture de la nb-ième bougie (contiguë)."""
    pos = pd.Series(np.arange(len(d)), index=d.index)
    o, c, idx = d.open.to_numpy(), d.close.to_numpy(), d.index
    out = []
    for t, s, extra in entrees:
        i = pos.get(t)
        if i is None:
            continue
        j = i + nb - 1
        if j >= len(d) or idx[j] - idx[i] != pd.Timedelta(minutes=5 * (nb - 1)):
            continue
        out.append((t, s, s * (c[j] / o[i] - 1) * 1e4 - extra))
    return pd.DataFrame(out, columns=["t", "sens", "brut_pb"])


def hasard(d, tr, nb, n=1000):
    if len(tr) < 10:
        return None
    r = (d.close.shift(-(nb - 1)) / d.open - 1).to_numpy() * 1e4
    ok = np.where(np.isfinite(r))[0]
    sens = tr.sens.to_numpy()
    vrai = tr.brut_pb.mean()
    return float(np.mean([(r[RNG.choice(ok, len(sens))] * sens).mean() >= vrai for _ in range(n)]))


def resume(tr, p):
    if len(tr) == 0:
        return {"n": 0}
    b = tr.brut_pb
    out = {"n": int(len(b)), "brut_pb": round(b.mean(), 2), "t_brut": round(b.mean() / (b.std() / np.sqrt(len(b))), 2),
           "net_taker_pb": round(b.mean() - TAKER_PB, 2), "net_maker_pb": round(b.mean() - MAKER_PB, 2),
           "gagnants_maker_pct": round(100 * (b > MAKER_PB).mean(), 1), "p_hasard": p}
    for nom, a, z in PERIODES:
        m = pd.Series(True, index=tr.index)
        if a:
            m &= tr.t >= pd.Timestamp(a, tz="UTC")
        if z:
            m &= tr.t < pd.Timestamp(z, tz="UTC")
        out[nom] = {"n": int(m.sum()), "brut_pb": round(b[m].mean(), 2) if m.any() else None}
    per = [out[nom]["brut_pb"] for nom, _, _ in PERIODES if out[nom]["n"] >= 30]
    if p is None or out["n"] < 30:
        v = "trop peu"
    elif all(x - TAKER_PB > 0 for x in per) and p < 0.01:
        v = "SOLIDE même au marché"
    elif all(x - MAKER_PB > 0 for x in per) and p < 0.01:
        v = "SOLIDE en ordres limite"
    elif per and per[-1] - MAKER_PB > 0 and p < 0.05:
        v = "PISTE (récente)"
    elif out["brut_pb"] > 0 and p < 0.05:
        v = "réel avant frais, mangé par les frais"
    else:
        v = "non"
    out["verdict"] = v
    return out


# --------------------------------------------------------------------------- pistes
def a_heure(d, h, m):
    return d.index[(d.index.hour == h) & (d.index.minute == m)]


def momentum_journee(d, seuil=0.0, premiere=False):
    out = []
    c = d.close
    for t in a_heure(d, 23, 30):
        debut = t.normalize()
        fin_sig = debut + pd.Timedelta(minutes=25 if premiere else 23 * 60 + 25)
        if debut not in d.index or fin_sig not in d.index:
            continue
        r = c[fin_sig] / d.open[debut] - 1
        if abs(r) > seuil:
            out.append((t, 1 if r > 0 else -1, 0.0))
    return out


def exces(d, k=4.0, suivre=False, nb=12):
    r = d.close / d.open - 1
    et = r.rolling(288).std().shift(1)
    z = (r / et).to_numpy()
    out, libre = [], 0
    for i in range(len(d) - 1):
        if i < libre or not np.isfinite(z[i]) or abs(z[i]) <= k:
            continue
        s = int(np.sign(z[i])) * (1 if suivre else -1)
        out.append((d.index[i + 1], s, 0.0))
        libre = i + 1 + nb
    return out


def avant_financement(d, f):
    if f is None:
        return []
    out = []
    for t in d.index[(d.index.minute == 0) & np.isin(d.index.hour, [7, 15, 23])]:
        dernier = f[:t]
        if len(dernier) == 0:
            continue
        taux = dernier.iloc[-1]
        if abs(taux - 0.0001) < 0.00005:
            continue
        out.append((t, -1 if taux > 0.0001 else 1, 0.0))  # contre le côté qui paie ; on sort juste avant -> 0 frais
    return out


def capture_financement(d, f, k=2.0):
    """Entrer 5 min AVANT le financement du côté qui le REÇOIT quand le taux est extrême (> k écarts-types sur
    90 jours), garder 1 h. Le financement reçu est ajouté au gain (BitMEX : c'est l'essentiel du gain)."""
    if f is None:
        return []
    moy, et = f.rolling(270).mean().shift(1), f.rolling(270).std().shift(1)
    out = []
    for t, taux in f.items():
        if not (et.get(t) == et.get(t)) or abs(taux - moy[t]) <= k * et[t]:
            continue
        e = (t - pd.Timedelta(minutes=5)).floor("5min")
        s = -1 if taux > 0 else 1  # taux positif : les acheteurs paient, les vendeurs reçoivent
        out.append((e, s, -abs(taux) * 1e4))  # extra négatif = argent reçu
    return out


def shen(d, mode):
    """Shen, Urquhart, Wang 2022 : on joue 16 h 30-17 h New York. ONFH = de 17 h la veille à 10 h ; SLH = 16 h-16 h 30
    (pente NÉGATIVE dans l'étude)."""
    ny = d.index.tz_convert("America/New_York")
    c = pd.Series(d.close.to_numpy(), index=ny)
    o = pd.Series(d.open.to_numpy(), index=ny)
    out = []
    for t in d.index[(ny.hour == 16) & (ny.minute == 30)]:
        tl = t.tz_convert("America/New_York")
        try:
            slh = c[tl - pd.Timedelta(minutes=5)] / o[tl - pd.Timedelta(minutes=30)] - 1
            onfh = c[tl.normalize() + pd.Timedelta(hours=9, minutes=55)] / c[tl.normalize() - pd.Timedelta(hours=7, minutes=5)] - 1
        except KeyError:
            continue
        x = {"onfh": onfh, "slh": -slh, "les2": 0.94 * onfh - 9.7 * slh}[mode]
        if x != 0:
            out.append((t, 1 if x > 0 else -1, 0.0))
    return out


def flux(d, k=2.0, suivre=True):
    """Déséquilibre acheteurs/vendeurs « au marché » sur 1 h (12 bougies) ; extrême (> k écarts-types sur 30 j)
    -> on suit (ou on joue le retour) pendant 1 h."""
    ratio = (d.achat.rolling(12).sum() / d.volume.rolling(12).sum()) - 0.5
    z = ((ratio - ratio.rolling(8640).mean()) / ratio.rolling(8640).std()).to_numpy()
    out, libre = [], 0
    for i in range(len(d) - 1):
        if i < libre or not np.isfinite(z[i]) or abs(z[i]) <= k:
            continue
        out.append((d.index[i + 1], int(np.sign(z[i])) * (1 if suivre else -1), 0.0))
        libre = i + 13
    return out


def meneur_btc(d, btc, k=3.0, nb=12):
    """Le BTC mène les autres cryptos de quelques minutes (lead-lag documenté) : bougie 5 min du BTC > k écarts-types
    alors que la crypto a bougé moins de la moitié -> on achète/vend la crypto à la bougie suivante, 1 h."""
    rb = (btc.close / btc.open - 1).reindex(d.index)
    ra = d.close / d.open - 1
    zb = (rb / rb.rolling(288).std().shift(1)).to_numpy()
    za = (ra / ra.rolling(288).std().shift(1)).to_numpy()
    out, libre = [], 0
    for i in range(len(d) - 1):
        if i < libre or not np.isfinite(zb[i]) or abs(zb[i]) <= k or not np.isfinite(za[i]):
            continue
        if za[i] * np.sign(zb[i]) > abs(zb[i]) / 2:
            continue
        out.append((d.index[i + 1], int(np.sign(zb[i])), 0.0))
        libre = i + 1 + nb
    return out


def trou_cme(d):
    """Rumeur de traders « le trou du CME se referme » : le CME ferme le vendredi 16 h Chicago et rouvre le dimanche
    17 h. À la réouverture, si le prix s'est éloigné de > 1 % du prix du vendredi, on joue le retour pendant 1 h."""
    ch = d.index.tz_convert("America/Chicago")
    c = pd.Series(d.close.to_numpy(), index=d.index)
    out = []
    for t in d.index[(ch.dayofweek == 6) & (ch.hour == 17) & (ch.minute == 0)]:
        ven = t - pd.Timedelta(hours=49, minutes=5)
        if ven not in c.index or t not in c.index:
            continue
        ecart = d.open[t] / c[ven] - 1
        if abs(ecart) > 0.01:
            out.append((t, -1 if ecart > 0 else 1, 0.0))
    return out


def echeance_deribit(d, sens):
    """Échéance des options Deribit, chaque vendredi 8 h UTC : l'heure APRÈS l'échéance (le prix « libéré »)."""
    return [(t, sens, 0.0) for t in d.index[(d.index.dayofweek == 4) & (d.index.hour == 8) & (d.index.minute == 0)]]


def heure_fixe(d, h, m, s):
    return [(t, s, 0.0) for t in a_heure(d, h, m)]


def ouverture_us(d):
    ny = d.index.tz_convert("America/New_York")
    ts = d.index[(ny.hour == 9) & (ny.minute == 30) & (ny.dayofweek < 5)]
    return [(t, 1, 0.0) for t in ts]


def principal():
    dossier, rapport, sortie = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    res = []
    btc = bougies(dossier, "BTCUSDT")
    for s in SYMBOLES:
        d = bougies(dossier, s)
        if d is None:
            print(s, "pas de données")
            continue
        f = financement(dossier, s)
        pistes = [
            ("1. Fin de journée : dernière 1/2 h suit la journée", momentum_journee(d), 6),
            ("1a. Idem, journée > 3 %", momentum_journee(d, 0.03), 6),
            ("1b. Dernière 1/2 h suit la 1re 1/2 h", momentum_journee(d, premiere=True), 6),
            ("2. Excès 5 min > 4 écarts-types : retour 1 h", exces(d), 12),
            ("2b. Excès 5 min : on SUIT 1 h (contrôle)", exces(d, suivre=True), 12),
            ("2c. Excès 5 min > 6 écarts-types : retour 1 h", exces(d, 6.0), 12),
            ("3. Heure avant le financement, contre le côté qui paie", avant_financement(d, f), 12),
            ("3b. Capture du financement extrême (côté qui reçoit, 1 h)", capture_financement(d, f), 12),
            ("3c. Capture financement, seuil 1,5 é.-t. (robustesse)", capture_financement(d, f, 1.5), 12),
            ("3d. Capture financement, seuil 3 é.-t. (robustesse)", capture_financement(d, f, 3.0), 12),
            ("3e. Capture financement, 10 min seulement", capture_financement(d, f), 2),
            ("3f. Capture financement : part du PRIX seul (sans le financement reçu)", [(t, s_, 0.0) for t, s_, _ in capture_financement(d, f)], 12),
            ("4. 22 h-23 h UTC achat", heure_fixe(d, 22, 0, 1), 12),
            ("6. Shen 2022 : 16h30-17h NY suit le début de journée", shen(d, "onfh"), 6),
            ("6b. Shen 2022 : 16h30-17h NY contre 16h-16h30", shen(d, "slh"), 6),
            ("6c. Shen 2022 : les deux signaux", shen(d, "les2"), 6),
            ("7. Flux acheteurs extrême 1 h : on SUIT 1 h", flux(d), 12),
            ("7b. Flux acheteurs extrême 1 h : RETOUR 1 h", flux(d, suivre=False), 12),
            ("7c. Flux très extrême (> 3 é.-t.) : on SUIT 1 h", flux(d, 3.0), 12),
        ]
        if s != "BTCUSDT" and btc is not None:
            pistes.append(("8. Le BTC mène : la crypto suit un gros mouvement du BTC, 1 h", meneur_btc(d, btc), 12))
            pistes.append(("8b. Le BTC mène : version 15 min", meneur_btc(d, btc, nb=3), 3))
        pistes.append(("9. Trou du CME (dimanche soir) : retour 1 h", trou_cme(d), 12))
        # 5 et 10 : sens choisi sur la 1re période seulement
        ent = ouverture_us(d)
        tr0 = trades(d, ent, 12)
        p1 = tr0[tr0.t < pd.Timestamp("2023-01-01", tz="UTC")]
        sens = 1 if len(p1) and p1.brut_pb.mean() > 0 else -1
        pistes.append((f"5. Ouverture Wall Street 1 h ({'achat' if sens > 0 else 'vente'}, choisi avant 2023)",
                       [(t, sens, 0.0) for t, _, _ in ent], 12))
        ent = echeance_deribit(d, 1)
        tr0 = trades(d, ent, 12)
        p1 = tr0[tr0.t < pd.Timestamp("2023-01-01", tz="UTC")]
        sens = 1 if len(p1) and p1.brut_pb.mean() > 0 else -1
        pistes.append((f"10. Heure après l'échéance Deribit vendredi 8 h ({'achat' if sens > 0 else 'vente'}, choisi avant 2023)",
                       echeance_deribit(d, sens), 12))
        for nom, ent, nb in pistes:
            tr = trades(d, ent, nb)
            r = resume(tr, hasard(d, tr, nb))
            r.update({"piste": nom, "marche": s, "debut": str(d.index[0].date()), "fin": str(d.index[-1].date())})
            res.append(r)
            print(nom, s, r.get("n"), r.get("brut_pb"), r.get("p_hasard"), r.get("verdict"), flush=True)
    sortie.write_text(json.dumps(res, indent=1, ensure_ascii=False, default=str))
    L = ["# Labo crypto « très court » avec les frais MoonX / BYDFi", "",
         f"Frais : au marché {TAKER_PB} pb aller-retour, en ordres limite {MAKER_PB} pb (1 pb = 0,01 %). "
         "« brut » = avant frais. p hasard < 0,05 = pas le hasard.", "",
         "| Piste | Marché | Trades | Brut pb | t | NET marché | NET limite | avant 2023 | 2023-24 | 2025-26 | p hasard | Verdict |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in res:
        if not r.get("n"):
            continue
        per = " | ".join(f"{r[n]['brut_pb']} ({r[n]['n']})" if r[n]["n"] else "-" for n, _, _ in PERIODES)
        L.append(f"| {r['piste']} | {r['marche']} | {r['n']} | {r['brut_pb']} | {r['t_brut']} | {r['net_taker_pb']} | "
                 f"**{r['net_maker_pb']}** | {per} | {r['p_hasard']} | {r['verdict']} |")
    L += ["", "Colonnes des périodes = brut pb (nombre de trades).",
          "Données : " + ", ".join(sorted({f"{r['marche']} {r['debut']}→{r['fin']}" for r in res}))]
    rapport.write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    principal()
