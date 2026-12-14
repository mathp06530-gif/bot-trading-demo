"""Labo « méthode visible d'Enzo - Trading IA » (14/12/2026).
Copie ce qu'on voit sur ses captures MoonX : levier x20-x25 isolé, plusieurs cryptos dans le même sens
au même moment, stop placé juste avant la liquidation, puis remonté au prix d'entrée quand le trade gagne,
objectif ~ -8 % (XRP : entrée 0,7708, TP 0,7091). Le sens vient de « l'IA » (inconnue) : on essaie
6 façons de choisir le sens + le hasard. Une décision par jour à 14 h UTC (heure de ses trades),
sortie au plus tard 23 h 55 après. Frais MoonX taker 0,055 % + glissement 1 pb (BTC/ETH) ou 3 pb.
Apprentissage 2021-2023, examen 2024-2026/11. Bougies 5 min : si stop et objectif dans la même bougie,
le stop compte en premier."""
import itertools, json, sys
import numpy as np
sys.path.insert(0, sys.argv[1]); from charge import charge, SYMS
OUT = sys.argv[2]
DAY = 288; HOLD = 287; H4 = 48; H1 = 12
FEE = {s: 0.00055 + (0.0001 if s in ("BTCUSDT", "ETHUSDT") else 0.0003) for s in SYMS}

def ema(x, n):
    a = 2 / (n + 1); out = np.empty_like(x); out[0] = x[0]
    for i in range(1, len(x)): out[i] = a * x[i] + (1 - a) * out[i - 1]
    return out
def rsi(c, n=14):
    d = np.diff(c, prepend=c[0]); up = np.where(d > 0, d, 0); dn = np.where(d < 0, -d, 0)
    au = ema(up, 2 * n - 1); ad = ema(dn, 2 * n - 1)
    return 100 - 100 / (1 + au / np.maximum(ad, 1e-12))

D = {s: charge(s) for s in SYMS}
bt, *_ , bc = D["BTCUSDT"]
# signal BTC 4 h EMA20/50, aligné sur la grille de temps
b4 = bc[H4 - 1::H4]; btc_tr = np.sign(ema(b4, 20) - ema(b4, 50)); btc_t4 = bt[H4 - 1::H4]

def signaux(s):
    t, o, h, l, c = D[s]
    c4 = c[H4 - 1::H4]; t4 = t[H4 - 1::H4]; e4 = np.sign(c4 - ema(c4, 50))
    c1 = c[H1 - 1::H1]; t1 = t[H1 - 1::H1]; r1 = rsi(c1)
    # instants de décision : bougie qui s'ouvre à 14:00 UTC
    idx = np.where((t // 60000) % 1440 == 14 * 60)[0]; idx = idx[(idx > DAY) & (idx + HOLD < len(t))]
    sig = {}
    def at(tt, arr, T):  # dernière valeur close AVANT T
        j = np.searchsorted(tt + 1, T, side="right") - 1  # t est l'ouverture ; close = ouverture+période
        return arr[np.clip(j - 1, 0, None)]
    T = t[idx]
    sig["tendance_btc_4h"] = at(btc_t4, btc_tr, T)
    sig["tendance_propre_4h"] = at(t4, e4, T)
    m24 = np.sign(c[idx - 1] / c[idx - DAY] - 1)
    sig["suivre_24h"] = m24; sig["contre_24h"] = -m24
    r = at(t1, r1, T); sig["rsi_1h_extremes"] = np.where(r < 30, 1, np.where(r > 70, -1, 0))
    rng = np.random.default_rng(abs(hash(s)) % 2**32)
    for k in range(20): sig[f"hasard_{k}"] = rng.choice([-1, 1], len(idx))
    return idx, sig

def trade(s, i, sens, tp, sl, be):
    t, o, h, l, c = D[s]; e = o[i]; f = FEE[s]
    hh = h[i:i + HOLD] / e - 1; ll = l[i:i + HOLD] / e - 1
    fav = hh if sens > 0 else -ll; adv = -ll if sens > 0 else hh   # mouvement pour / contre
    n = len(fav); stop = np.full(n, sl)
    if be:
        a = np.argmax(fav >= be)
        if fav[a] >= be and a + 1 < n: stop[a + 1:] = 0.0   # stop au prix d'entrée dès la bougie suivante
    hit_sl = adv >= stop; hit_tp = fav >= tp
    js = np.argmax(hit_sl) if hit_sl.any() else n; jt = np.argmax(hit_tp) if hit_tp.any() else n
    if js <= jt and js < n: r = -stop[js]
    elif jt < n: r = tp
    else: r = sens * (c[i + HOLD - 1] / e - 1)
    return r - 2 * f

L = 25
TPS = [0.02, 0.04, 0.08]; SLS = [0.5 / L, 0.85 / L]; BES = [0, 0.01, 0.02]
res = {}; batches = {}
SIG = {s: signaux(s) for s in SYMS}
for s in SYMS:
    idx, sig = SIG[s]
    yrs = (D[s][0][idx] // (365.25 * 86400000) + 1970).astype(int)
    for name, sv in sig.items():
        for tp, sl, be in itertools.product(TPS, SLS, BES):
            key = (name, tp, sl, be)
            for i, sv1, y, T in zip(idx, sv, yrs, D[s][0][idx]):
                if sv1 == 0: continue
                r = trade(s, i, int(sv1), tp, sl, be)
                res.setdefault(key, []).append((int(y), s, r))
                batches.setdefault(key, {}).setdefault(int(T // 86400000), []).append(r)

def stats(rows, lo, hi):
    r = np.array([x[2] for x in rows if lo <= x[0] <= hi])
    if len(r) == 0: return dict(n=0)
    return dict(n=int(len(r)), gagnants=round(float((r > 0).mean()) * 100, 1),
                prix_moy_pct=round(float(r.mean()) * 100, 3), marge_moy_pct=round(float(r.mean()) * L * 100, 1))
out = []
for key, rows in res.items():
    name, tp, sl, be = key
    out.append(dict(signal=name, tp=tp, sl=round(sl, 4), be=be, appr=stats(rows, 2021, 2023), exam=stats(rows, 2024, 2026),
                    par_annee={y: stats(rows, y, y).get("prix_moy_pct") for y in range(2021, 2027)}))
json.dump(out, open(OUT + "/tous_reglages.json", "w"), indent=0)
# résumé : par famille de signal, meilleur réglage choisi sur l'apprentissage, jugé à l'examen
fams = sorted(set(o["signal"].split("_")[0] if o["signal"].startswith("hasard") else o["signal"] for o in out))
lines = []
for fam in fams:
    cand = [o for o in out if (o["signal"].startswith("hasard") if fam == "hasard" else o["signal"] == fam)]
    if fam == "hasard":
        ex = np.array([o["exam"]["prix_moy_pct"] for o in cand]); ap = np.array([o["appr"]["prix_moy_pct"] for o in cand])
        lines.append(f"hasard (20 tirages x 18 réglages) : apprentissage moy {ap.mean():+.3f} %/trade, examen moy {ex.mean():+.3f} %, "
                     f"meilleur examen {ex.max():+.3f} %, positifs à l'examen {int((ex>0).sum())}/{len(ex)}")
        continue
    best = max(cand, key=lambda o: o["appr"]["prix_moy_pct"])
    npos = sum(1 for o in cand if o["appr"]["prix_moy_pct"] > 0 and o["exam"]["prix_moy_pct"] > 0)
    lines.append(f"{fam} : meilleur appr TP {best['tp']*100:.0f} % stop {best['sl']*100:.1f} % BE {best['be']*100:.0f} % -> "
                 f"appr {best['appr']} | examen {best['exam']} | années {best['par_annee']} | réglages positifs appr ET examen {npos}/{len(cand)}")
# réglage « copie Enzo » : TP 8 %, stop 3,4 %, BE 1 %
for o in out:
    if o["tp"] == 0.08 and abs(o["sl"] - 0.034) < 1e-6 and o["be"] == 0.01 and not o["signal"].startswith("hasard"):
        lines.append(f"COPIE ENZO (TP 8 %, stop 3,4 %, BE 1 %) {o['signal']} : appr {o['appr']} | examen {o['exam']}")
open(OUT + "/resume.txt", "w").write("\n".join(lines) + "\n"); print("\n".join(lines))
# séries journalières pour le compte simulé
ser = {"|".join(map(str, k)): {d: v for d, v in b.items()} for k, b in batches.items() if not k[0].startswith("hasard_") or k[0] in ("hasard_0", "hasard_1", "hasard_2")}
json.dump(ser, open(OUT + "/lots_journaliers.json", "w"))
