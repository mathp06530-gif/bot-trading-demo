"""Lit les résumés du labo et sort les chiffres clés (apprentissage 2021-23, examen 2024-26)."""
import sys, json
from pathlib import Path
import numpy as np

FILTRES = {"0": "aucun", "1": "avec tendance 1 h", "2": "contre tendance", "3": "après choc"}
FRAIS_PB = 4.0  # maker aller + maker entrée... (repère : 2 ordres limite = 4 pb)

def agg(r, ans):
    n = sum(r[str(y)][0] for y in ans); s = sum(r[str(y)][1] for y in ans); w = sum(r[str(y)][3] for y in ans)
    return n, (s / n * 1e4 if n else 0.0), (w / n * 100 if n else 0.0)

def main(dossier):
    fichiers = [f for f in sorted(Path(dossier).glob("*.json")) if f.stem != "tableau"]
    data = {f.stem: json.load(open(f)) for f in fichiers}
    combos = list(next(iter(data.values()))["vrai"].keys())
    IS, OOS = range(2021, 2024), range(2024, 2027)
    lignes = []
    for cb in combos:
        for sym, d in data.items():
            n1, m1, w1 = agg(d["vrai"][cb], IS); n2, m2, w2 = agg(d["vrai"][cb], OOS)
            nm, mm, wm = agg(d["melange"][cb], list(IS) + list(OOS))
            lignes.append((sym, cb, n1, m1, w1, n2, m2, w2, nm, mm))
    L = lignes
    print("Couples crypto x réglage :", len(L))
    pos_is = [x for x in L if x[3] > 0 and x[2] >= 100]
    print("Positifs à l'apprentissage (>=100 trades) :", len(pos_is))
    pos_both = [x for x in pos_is if x[6] > 0 and x[5] >= 50]
    print("... et encore positifs à l'examen :", len(pos_both))
    print("... et PAS positifs sur prix mélangés :", len([x for x in pos_both if x[9] <= 0]))
    print("\nTop 15 apprentissage (crypto, réglage n|k|a|s|T|filtre, trades, pb/trade, % gagnants) -> examen")
    for x in sorted(pos_is, key=lambda x: -x[3])[:15]:
        print(f"{x[0]:5s} {x[1]:28s} IS {x[2]:6d} {x[3]:+6.2f} pb {x[4]:4.1f}% | EXAMEN {x[5]:6d} {x[6]:+6.2f} pb {x[7]:4.1f}% | mélangé {x[9]:+6.2f}")
    print("\nTous les marchés ensemble, meilleur réglage à l'apprentissage :")
    tot = {}
    for x in L:
        t = tot.setdefault(x[1], [0, 0, 0, 0, 0, 0])
        t[0] += x[2]; t[1] += x[3] * x[2]; t[2] += x[5]; t[3] += x[6] * x[5]; t[4] += x[8]; t[5] += x[9] * x[8]
    rows = [(cb, t[0], t[1] / max(t[0], 1), t[2], t[3] / max(t[2], 1), t[5] / max(t[4], 1)) for cb, t in tot.items()]
    for r in sorted(rows, key=lambda r: -r[2])[:10]:
        print(f"{r[0]:28s} IS {r[1]:8d} {r[2]:+6.2f} pb | EXAMEN {r[3]:8d} {r[4]:+6.2f} pb | mélangé {r[5]:+6.2f}")
    print("\nMoyenne par filtre (tous réglages, tous marchés, examen, pb/trade) :")
    for f, nom in FILTRES.items():
        z = [x for x in L if x[1].endswith("|" + f)]
        n = sum(x[5] for x in z); m = sum(x[6] * x[5] for x in z) / max(n, 1)
        mm = sum(x[9] * x[8] for x in z) / max(sum(x[8] for x in z), 1)
        print(f"  {nom:20s} {m:+6.2f} pb  (mélangé {mm:+6.2f})")
    print("\nMeilleure moyenne brute (avant frais) d'un réglage, tous marchés, examen :",
          f"{max(r[4] for r in rows) + FRAIS_PB:+.2f} pb (au mieux, frais de 2 ordres limite ajoutés)")
    json.dump(dict(lignes=L), open(Path(dossier) / "tableau.json", "w"))

if __name__ == "__main__":
    main(sys.argv[1])
