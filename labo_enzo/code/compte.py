"""Compte simulé 300 € avec la méthode copiée d'Enzo, et nombre de « belles captures » qu'elle produit."""
import json, sys
import numpy as np
R = sys.argv[1]; L = 25
ser = json.load(open(R + "/lots_journaliers.json"))
J0 = int(np.datetime64("2024-01-01", "D").astype(int)); J1 = int(np.datetime64("2026-12-01", "D").astype(int))
lines = []
for key in ["tendance_btc_4h|0.08|0.034|0.01", "contre_24h|0.08|0.034|0.01", "hasard_0|0.08|0.034|0.01"]:
    b = {int(d): v for d, v in ser[key].items()}
    allr = np.array([r for d, v in b.items() if J0 <= d < J1 for r in v]) * L
    mois = (J1 - J0) / 30.4
    lines.append(f"\n== {key} (examen 2024-11/2026, marge x{L}) ==")
    lines.append(f"trades {len(allr)}, gagnants {np.mean(allr>0)*100:.0f} %, captures ≥ +40 % : {int((allr>=0.4).sum())} "
                 f"(~{(allr>=0.4).sum()/mois:.0f}/mois), captures ≥ +70 % : {int((allr>=0.7).sum())}, "
                 f"trades perdants : {int((allr<0).sum())} (~{(allr<0).sum()/mois:.0f}/mois)")
    for f in (0.05, 0.10, 0.20):
        # capital : chaque jour, chaque position engage f x capital en marge ; tout est fermé avant le lendemain
        days = np.arange(J0, J1); daily = np.array([1 + f * np.sum(np.array(b.get(d, [])) * L) for d in days])
        daily = np.maximum(daily, 0)
        x2 = ruin = half = 0; fins = []
        for s in range(0, len(days) - 30):
            cap = np.cumprod(daily[s:s + 30]); fin = cap[-1]
            fins.append(fin); x2 += cap.max() >= 2 or fin >= 2; ruin += cap.min() <= 0.1; half += fin <= 0.5
        n = len(fins); tot = np.prod(daily)
        lines.append(f"marge {int(f*100)} % du compte par position : x2 en 30 j {x2/n*100:.0f} %, tout perdre {ruin/n*100:.0f} %, "
                     f"perdre la moitié {half/n*100:.0f} %, médiane 300 € -> {np.median(fins)*300:.0f} €, "
                     f"300 € gardés 2024-2026 sans s'arrêter -> {tot*300:.2f} €")
open(R + "/compte_simule.txt", "w").write("\n".join(lines) + "\n"); print("\n".join(lines))
