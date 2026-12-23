"""Historique de l'armée pour les graphiques de la page de suivi (docs/armee/historique.json).

Ne touche ni au robot ni au compte : relit seulement les anciennes versions de docs/armee/etat.json
enregistrées dans git (une par heure) et en tire :
  - la courbe du VRAI résultat de l'armée (dépôts faits à la main retirés, voir DEPOTS dans reglages.py) ;
  - la liste complète des trades fermés (Capital.com n'en renvoie que les plus récents).
Incrémental : chaque lancement ne lit que les heures nouvelles.
"""
import json
import subprocess
from datetime import datetime
from pathlib import Path

from armee import reglages as R

RACINE = Path(__file__).resolve().parent.parent
SORTIE = RACINE / "docs" / "armee" / "historique.json"
ETAT = "docs/armee/etat.json"


def git(*args):
    return subprocess.run(["git", *args], cwd=RACINE, capture_output=True, text=True, check=True).stdout


def depots_avant(date_iso):
    return sum(d["euros"] for d in R.DEPOTS if d["date"] <= date_iso)


def principal():
    hist = json.loads(SORTIE.read_text()) if SORTIE.exists() else {"points": [], "fermes": []}
    deja = {p["t"][:13] for p in hist["points"]}
    vus = {(f["date"], f["marche"], f["euros"], f["type"]) for f in hist["fermes"]}
    depuis = hist["points"][-1]["t"] if hist["points"] else "2026-12-02T07:00:00Z"
    lignes = git("log", "--reverse", f"--since={depuis}", "--format=%H %cI", "origin/main", "--", ETAT).split("\n")
    par_heure = {}
    for l in lignes:
        if l.strip():
            h, d = l.split(" ", 1)
            t = datetime.fromisoformat(d).astimezone().strftime("%Y-%m-%dT%H")
            par_heure[t] = h        # dernière version de chaque heure
    for heure, h in sorted(par_heure.items()):
        try:
            e = json.loads(git("show", f"{h}:{ETAT}"))
        except Exception:
            continue
        c, dep = e.get("compte") or {}, e.get("depart") or {}
        if c.get("solde") is None or dep.get("solde") is None:
            continue
        for f in e.get("fermes") or []:
            cle = (f.get("date"), f.get("marche"), f.get("euros"), f.get("type"))
            if cle not in vus and f.get("date"):
                vus.add(cle)
                hist["fermes"].append(f)
        if heure in deja:
            continue
        t = e.get("maj") or heure + ":00:00Z"
        latent = float(c.get("latent") or 0)
        encaisse = float(c["solde"]) - latent - float(dep["solde"]) - depots_avant(t[:16] + "Z")
        hist["points"].append({"t": t, "encaisse": round(encaisse, 2), "latent": round(latent, 2),
                               "total": round(encaisse + latent, 2), "positions": len(e.get("positions") or [])})
        deja.add(heure)
    hist["points"].sort(key=lambda p: p["t"])
    hist["fermes"].sort(key=lambda f: f["date"])
    hist["depots"] = R.DEPOTS
    SORTIE.write_text(json.dumps(hist, ensure_ascii=False, separators=(",", ":")))
    print(f"{len(hist['points'])} points, {len(hist['fermes'])} lignes fermées.")


if __name__ == "__main__":
    principal()
