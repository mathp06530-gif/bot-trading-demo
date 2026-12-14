"""Effet du levier x25 : on rejoue au hasard (tirage avec remise) les vrais trades de l'examen
2024-26 du meilleur réglage, sur 30 jours, compte de 100 EUR, position = 25 x le compte.
Liquidation si une perte atteint ~ -3,5 % du prix (1/25 moins la marge de maintien).
Usage : python levier.py DOSSIER_BOUGIES "n|k|a|s|T|filtre" UNITE"""
import sys, numpy as np
sys.path.insert(0, __import__("os").path.dirname(__file__))
import labo

def trades(dossier, cb, unite):
    n, k, a, s, T, f = cb.split("|")
    out_t, out_r = [], []
    for sym in labo.CRYPTOS:
        d = dict(np.load(f"{dossier}/{sym}.npz"))
        slip = 0.0001 if sym in ("BTC", "ETH") else 0.0003
        res = labo.tourne(labo.regroupe(d, unite), slip, [(int(n), float(k), float(a), float(s), int(T), int(f))], unite)
        tt, rr, _ = next(iter(res.values()))
        m = tt >= labo.COUPURE
        out_t.append(tt[m]); out_r.append(rr[m])
    t = np.concatenate(out_t); r = np.concatenate(out_r)
    return t, r

def monte_carlo(r, par_jour, levier=25, jours=30, essais=20000, graine=1):
    rng = np.random.default_rng(graine)
    n = max(1, int(par_jour * jours))
    tirs = rng.choice(r, size=(essais, n))
    pertes = np.maximum(levier * tirs, -1.0)          # perte max = toute la mise
    compte = np.cumprod(1 + pertes, axis=1)
    ruine = (compte.min(axis=1) < 0.10)
    fin = np.where(ruine, 0.0, compte[:, -1]) * 100
    return dict(trades=n, double=float((fin >= 200).mean()), ruine=float(ruine.mean()),
                mediane=float(np.median(fin)), gagnant=float((fin > 100).mean()))

if __name__ == "__main__":
    dossier, cb, unite = sys.argv[1], sys.argv[2], int(sys.argv[3])
    t, r = trades(dossier, cb, unite)
    jours = (t.max() - t.min()) / 86400
    pj = len(r) / jours
    print(f"réglage {cb} en {unite} min : {len(r)} trades examen, {pj:.1f}/jour (10 cryptos), {r.mean()*1e4:+.2f} pb/trade")
    for lev in (1, 5, 25):
        print(f"  levier x{lev:<3d}", monte_carlo(r, pj, lev))
    # version « tranquille » : 1 trade par jour seulement
    print("  x25, 1 trade/jour", monte_carlo(r, 1, 25))
