"""Scalp à la sortie des chiffres US sur les cryptos (BTC, ETH, SOL...).
Les chiffres importants (emploi NFP, inflation CPI/PPI, ventes au détail, inscriptions chômage)
sortent à 8 h 30 heure de New York ; la Fed (FOMC) à 14 h. Sans calendrier : on regarde la
bougie 1 min de 8 h 30 (et de 14 h) ; si elle bouge de plus de K écarts-types (= vrai chiffre
surprenant), on SUIT le mouvement (ou on le CONTRE), entrée au marché à l'ouverture de la
minute suivante, sortie après H minutes ou stop 1 %. Frais taker MoonX + glissement x2
(volatilité de l'annonce). Apprentissage 2021-23, examen 2024-26 ; témoin = même chose à
9 h 30 un jour sans annonce particulière (minute de contrôle 10 h 37).
Usage : python macro.py DOSSIER_BOUGIES"""
import sys, numpy as np
from pathlib import Path
from zoneinfo import ZoneInfo
import datetime as dt
sys.path.insert(0, str(Path(__file__).parent))
from suiveur_btc import simule
import labo
NY = ZoneInfo("America/New_York")

def minutes_ny(t):
    # décalage NY (heure d'été/hiver) par jour
    jours = np.unique(t // 86400)
    dec = {j: int(dt.datetime.fromtimestamp(int(j * 86400 + 43200), NY).utcoffset().total_seconds() // 60) for j in jours}
    off = np.array([dec[j] for j in t // 86400])
    return ((t // 60) + off) % 1440

dossier = sys.argv[1]; pos = 0; tot = 0
for s in labo.CRYPTOS[:6]:
    d = dict(np.load(Path(dossier) / f"{s}.npz"))
    o, h, l, c = [np.ascontiguousarray(d[x], dtype=np.float64) for x in "ohlc"]
    t = d["t"]; mny = minutes_ny(t); semaine = ((t // 86400) + 3) % 7 < 5
    r = c / o - 1
    sd = np.sqrt(np.convolve(r**2, np.ones(1440) / 1440, "full")[:len(r)])
    slip = 2 * (0.0001 if s in ("BTC", "ETH") else 0.0003)
    for heure, nom in ((510, "8h30"), (840, "14h00 Fed"), (637, "témoin 10h37")):
        for K in (3.0, 6.0):
            base = (mny == heure) & semaine & (np.abs(r) > K * sd)
            for sens_nom, sg in (("suit", 1), ("contre", -1)):
                sig = np.where(base, sg * np.sign(r), 0).astype(np.int8)
                for H in (5, 15, 60):
                    tt, rr = simule(t, o, h, l, c, sig, H, 0.01, slip)
                    a = rr[tt < labo.COUPURE]; b = rr[tt >= labo.COUPURE]
                    if len(a) < 10 or len(b) < 10: continue
                    ok = a.mean() > 0 and b.mean() > 0
                    if not nom.startswith("témoin"): tot += 1; pos += ok
                    print(f"{s:4s} {nom:12s} K{K} {sens_nom:6s} H{H:>2d} | app {len(a):4d} {a.mean()*1e4:+7.1f} pb | ex {len(b):4d} {b.mean()*1e4:+7.1f} pb{'  <==' if ok else ''}", flush=True)
print(f"positifs apprentissage ET examen (hors témoin) : {pos}/{tot}")
