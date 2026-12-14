"""Teste chaque stratégie de chaque fiche (ses règles, son unité de temps) sur BTC/ETH/SOL/BNB/XRP,
puis fabrique la stratégie mère et écrit RESULTATS.md + NOTES.md.

Usage : python -m labo_videos.lancer
"""
import glob
import json
import os
import traceback

from .mere import fabriquer_mere
from .tester import evaluer

ICI = os.path.dirname(__file__)


def _strategies(fiche):
    for k, st in enumerate(fiche.get("strategies") or []):
        if st and st.get("achat") is not None and st.get("stop"):
            yield k, st


def tester_fiches():
    lignes = []
    for chemin in sorted(glob.glob(os.path.join(ICI, "fiches", "*.json"))):
        fiche = json.load(open(chemin))
        vid = fiche.get("video_id", os.path.basename(chemin)[:-5])
        sortie = os.path.join(ICI, "resultats", vid + ".json")
        if os.path.exists(sortie) and os.path.getmtime(sortie) >= os.path.getmtime(chemin):
            lignes += json.load(open(sortie))
            continue
        res = []
        for k, st in _strategies(fiche):
            ligne = {"video_id": vid, "titre": fiche.get("titre_youtube"), "n": k, "nom": st.get("nom"),
                     "fidelite": st.get("fidelite"), "strategie": st}
            try:
                ligne["resultat"] = evaluer(st)
            except Exception as e:  # règle illisible : on le note, on continue
                ligne["resultat"] = {"verdict": "illisible", "erreur": f"{type(e).__name__}: {e}"}
                traceback.print_exc()
            print(vid, k, st.get("nom"), "->", ligne["resultat"]["verdict"])
            res.append(ligne)
        json.dump(res, open(sortie, "w"), ensure_ascii=False, indent=1, default=int)
        lignes += res
    return lignes


def _notes():
    """Toutes les notes de toutes les vidéos, regroupées par thème (pour bâtir la stratégie mère)."""
    themes = {}
    for chemin in sorted(glob.glob(os.path.join(ICI, "fiches", "*.json"))):
        f = json.load(open(chemin))
        for theme, items in (f.get("notes") or {}).items():
            for it in items or []:
                themes.setdefault(theme, []).append(f"{it}  _(vidéo {f.get('video_id')})_")
    out = ["# Toutes les notes prises par Gemini, par thème", ""]
    for theme, items in themes.items():
        out += [f"## {theme.replace('_', ' ').capitalize()} ({len(items)})", ""] + [f"- {i}" for i in items] + [""]
    return "\n".join(out)


def main():
    lignes = tester_fiches()
    fiches = glob.glob(os.path.join(ICI, "fiches", "*.json"))
    mere = fabriquer_mere(lignes)
    json.dump(mere, open(os.path.join(ICI, "resultats", "mere.json"), "w"), ensure_ascii=False, indent=1, default=int)
    out = ["# Labo vidéos : résultats", "",
           f"Vidéos regardées : {len(fiches)} / {len(json.load(open(os.path.join(ICI, 'videos.json'))))} ; "
           f"stratégies testées : {len(lignes)}.",
           "Frais MoonX 0,10 % aller-retour compris. Développement = jusqu'à fin 2022, examen = 2023-2026 (jamais vu).",
           "Rendement par trade SANS levier : avec un levier x10, gains ET pertes sont x10.", "",
           "| Vidéo | Stratégie | Unité | Dev : trades / moy % | Prix mélangés moy % | Examen : trades / moy % | Verdict |",
           "|---|---|---|---|---|---|---|"]
    for l in sorted(lignes, key=lambda l: l["resultat"].get("verdict", "")):
        r = l["resultat"]
        if "developpement_2018_2022" not in r:
            out.append(f"| {l['video_id']} | {l['nom']} | - | - | - | - | {r['verdict']} |")
            continue
        d, m, e = r["developpement_2018_2022"], r["prix_melanges_2018_2022"], r["examen_2023_2026"]
        out.append(f"| [{l['video_id']}](https://youtu.be/{l['video_id']}) | {l['nom']} | {r['unite']} | "
                   f"{d['trades']} / {d['moy_pct']} | {m['moy_pct']} | {e['trades']} / {e['moy_pct']} | {r['verdict']} |")
    out += ["", "## Stratégie mère", "", mere.get("texte", "Pas encore assez de règles qui tiennent.")]
    open(os.path.join(ICI, "RESULTATS.md"), "w").write("\n".join(out) + "\n")
    open(os.path.join(ICI, "NOTES.md"), "w").write(_notes() + "\n")
    print("\n".join(out[-6:]))


if __name__ == "__main__":
    main()
