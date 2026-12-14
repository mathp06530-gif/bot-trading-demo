"""Pistes « microstructure » de scalping (études d'événements, bougies 1 min Binance perpétuels).
Pour chaque piste on mesure le gain BRUT moyen (avant frais) dans le sens du signal, sur
l'apprentissage 2021-23 et l'examen 2024-26, comparé à la barre des frais MoonX :
  4 pb  = entrée + sortie en ordres limite (cas rêvé, rempli à chaque fois)
  11 pb = entrée + sortie au marché (0,055 % x 2), + glissement.
Pistes :
 A. Flux agresseurs (déséquilibre volume acheteur / vendeur, Cont et al. « order flow imbalance ») :
    déséquilibre extrême sur 5 min -> suite OU retournement sur 1, 5, 15 min.
 B. BTC entraîne les autres (lead-lag, papiers « Bitcoin leads altcoins ») : BTC bouge fort sur
    1 min, l'autre crypto a moins bougé -> rattrapage sur 1, 5, 15 min.
 C. Minute du financement (00 h, 08 h, 16 h UTC) : mouvement avant/après.
 D. Effet « quart d'heure » / tour de bougie (arXiv 2607.09426) : meilleure minute de l'heure.
 E. Grosses bougies 1 min (cascades de liquidations) : retournement sur 1, 5, 15, 60 min.
Usage : python profond.py DOSSIER_BOUGIES"""
import sys, numpy as np
from pathlib import Path
CRYPTOS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "ADA", "BNB", "LINK", "AVAX", "LTC"]
COUPURE = 1704067200
H = [1, 5, 15, 60]

def charge(dossier, s):
    d = dict(np.load(Path(dossier) / f"{s}.npz"))
    return d

def futur(c, h):
    r = np.full(len(c), np.nan); r[:-h] = c[h:] / c[:-h] - 1; return r

def bilan(nom, sig, d, seuil_min=200):
    """sig : +1/-1/0 par bougie (signal à la clôture). Gain brut moyen en pb dans le sens du signal."""
    t, c = d["t"], d["c"]
    ligne = [nom]
    for h in H:
        f = futur(c, h) * sig
        m = (sig != 0) & ~np.isnan(f)
        a = m & (t < COUPURE); b = m & (t >= COUPURE)
        ligne.append((h, int(a.sum()), np.nanmean(f[a]) * 1e4 if a.sum() > seuil_min else np.nan,
                      int(b.sum()), np.nanmean(f[b]) * 1e4 if b.sum() > seuil_min else np.nan))
    return ligne

def affiche(l):
    txt = f"{l[0]:42s}"
    for h, na, ma, nb, mb in l[1:]:
        txt += f" | {h:>2d}min app {ma:+6.2f} ex {mb:+6.2f} ({nb})"
    print(txt, flush=True)

def main(dossier):
    D = {s: charge(dossier, s) for s in CRYPTOS}
    # alignement temporel sur BTC
    tb = D["BTC"]["t"]
    meilleurs = []
    print("=== A. Flux agresseurs (déséquilibre 5 min, z > 3) : + = SUITE, - = retournement attendu ===")
    for s, d in D.items():
        v, vb = d["v"], d["vb"]
        k = 5
        cs_v = np.convolve(v, np.ones(k), "full")[:len(v)]; cs_b = np.convolve(vb, np.ones(k), "full")[:len(v)]
        desq = np.where(cs_v > 0, 2 * cs_b / np.maximum(cs_v, 1e-12) - 1, 0)
        # z-score glissant sur 1 jour
        w = 1440
        mu = np.convolve(desq, np.ones(w) / w, "full")[:len(v)]
        sd = np.sqrt(np.maximum(np.convolve(desq**2, np.ones(w) / w, "full")[:len(v)] - mu**2, 1e-12))
        z = (desq - mu) / sd
        sig = np.where(z > 3, 1, np.where(z < -3, -1, 0)).astype(float)
        l = bilan(f"A {s} flux z>3 (suite)", sig, d); affiche(l); meilleurs.append(l)
    print("=== B. BTC entraîne les autres : BTC 1 min > 4 écarts-types, l'autre < moitié ===")
    cb = D["BTC"]["c"]; rb = np.concatenate([[0], cb[1:] / cb[:-1] - 1])
    sdb = np.sqrt(np.convolve(rb**2, np.ones(1440) / 1440, "full")[:len(rb)])
    for s, d in D.items():
        if s == "BTC": continue
        idx = np.searchsorted(tb, d["t"]); ok = (idx < len(tb)) & (tb[np.minimum(idx, len(tb) - 1)] == d["t"])
        rbs = np.where(ok, rb[np.minimum(idx, len(tb) - 1)], 0); sds = np.where(ok, sdb[np.minimum(idx, len(tb) - 1)], 1)
        c = d["c"]; r = np.concatenate([[0], c[1:] / c[:-1] - 1])
        sig = np.where((rbs > 4 * sds) & (r < 0.5 * rbs), 1, np.where((rbs < -4 * sds) & (r > 0.5 * rbs), -1, 0)).astype(float)
        l = bilan(f"B {s} rattrape BTC", sig, d); affiche(l); meilleurs.append(l)
    print("=== C. Minute du financement (achat 5 min avant 00/08/16 h UTC, signe = sens des 55 min d'avant) ===")
    for s, d in D.items():
        t, c = d["t"], d["c"]
        mn = (t // 60) % 480
        avant = np.full(len(c), np.nan); avant[55:] = c[55:] / c[:-55] - 1
        sig = np.where(mn == 475, np.sign(avant), 0); sig = np.nan_to_num(sig)
        l = bilan(f"C {s} suite avant financement", sig, d); affiche(l); meilleurs.append(l)
        sig2 = np.where(mn == 0, -np.sign(np.nan_to_num(avant)), 0)
        l = bilan(f"C {s} retournement après financement", sig2, d); affiche(l); meilleurs.append(l)
    print("=== D. Minute de l'heure : meilleure minute choisie sur l'apprentissage, jugée à l'examen (1 min) ===")
    for s, d in D.items():
        t, c = d["t"], d["c"]; f1 = futur(c, 1); mn = (t // 60) % 60
        app = t < COUPURE
        moy = np.array([np.nanmean(f1[app & (mn == m)]) for m in range(60)])
        m0 = int(np.nanargmax(np.abs(moy))); sens = np.sign(moy[m0])
        ex = np.nanmean(f1[~app & (mn == m0)]) * sens
        print(f"D {s:5s} minute {m0:2d} sens {int(sens):+d} : app {abs(moy[m0])*1e4:+.2f} pb, examen {ex*1e4:+.2f} pb", flush=True)
    print("=== E. Grosse bougie 1 min (> 6 écarts-types) : retournement ===")
    for s, d in D.items():
        c = d["c"]; r = np.concatenate([[0], c[1:] / c[:-1] - 1])
        sd = np.sqrt(np.convolve(r**2, np.ones(1440) / 1440, "full")[:len(r)])
        sig = np.where(r > 6 * sd, -1, np.where(r < -6 * sd, 1, 0)).astype(float)
        l = bilan(f"E {s} retournement après choc", sig, d); affiche(l); meilleurs.append(l)
    # synthèse
    tout = [(l[0], h, ma, mb) for l in meilleurs for (h, na, ma, nb, mb) in l[1:] if not np.isnan(ma) and not np.isnan(mb)]
    print("\nCas où brut > 4 pb à l'apprentissage ET à l'examen (barre des ordres limite) :")
    for x in tout:
        if x[2] > 4 and x[3] > 4: print(f"  {x[0]} {x[1]} min : app {x[2]:+.2f} ex {x[3]:+.2f}")
    print("Cas où brut > 12 pb aux deux (barre des ordres au marché) :")
    for x in tout:
        if x[2] > 12 and x[3] > 12: print(f"  {x[0]} {x[1]} min : app {x[2]:+.2f} ex {x[3]:+.2f}")

if __name__ == "__main__":
    main(sys.argv[1])
