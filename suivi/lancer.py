"""Boucle du suivi fictif : un tour toutes les 10 s environ, enregistrement sur main (docs/suivi/etat.json).

python -m suivi.lancer [minutes]        en direct, depuis GitHub Actions
python -m suivi.lancer --essai          quelques tours sans rien enregistrer
"""
import json
import os
import subprocess
import sys
import time
import traceback

from . import controle, sources
from .robot import Robot, neuf

DEPOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = "/tmp/suivi-publication"  # copie à part : publier ne touche jamais au code qui tourne
CHEMIN = "docs/suivi/etat.json"


def git(*a, ou=PUB, check=True):
    return subprocess.run(["git", *a], cwd=ou, check=check, capture_output=True, text=True, timeout=90)


def charger():
    git("fetch", "-q", "origin", "main", ou=DEPOT)
    git("worktree", "prune", ou=DEPOT)
    if not os.path.exists(PUB):
        git("worktree", "add", "-q", "--detach", PUB, "origin/main", ou=DEPOT)
    git("reset", "-q", "--hard", "origin/main")
    p = os.path.join(PUB, CHEMIN)
    if not os.path.exists(p):
        return neuf(time.time())
    with open(p) as f:  # un fichier abîmé arrête le robot : repartir de zéro effacerait l'historique
        return json.load(f)


def publier(etat):
    texte = json.dumps(etat, ensure_ascii=False, separators=(",", ":"))
    for essai in range(6):
        try:
            git("fetch", "-q", "origin", "main")
            git("reset", "-q", "--hard", "origin/main")
            p = os.path.join(PUB, CHEMIN)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p + ".tmp", "w") as f:
                f.write(texte)
            os.replace(p + ".tmp", p)
            git("add", CHEMIN)
            if git("diff", "--cached", "--quiet", check=False).returncode == 0:
                return True
            git("commit", "-qm", "Tour suivi " + time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime()))
            git("push", "-q", "origin", "HEAD:main")
            return True
        except (subprocess.SubprocessError, OSError) as e:
            print("publication, essai", essai + 1, type(e).__name__, flush=True)
            time.sleep(1 + 2 * essai)
    return False


def moment_critique(etat, t):
    """Ne pas s'arrêter juste avant une entrée, une sortie ou la clôture de Wall Street."""
    if etat["a_prendre"]:
        return True
    if any(p["fin"] and -60 < p["fin"] - t < 240 for c in etat["comptes"].values() for p in c["ouverts"]):
        return True
    return any(-240 < t - d.get("fin", 0) < 960 for d in etat["ws"]["dernier"].values())


def principal(minutes=335, essai=False):
    robot = Robot(neuf(time.time()) if essai else charger())
    debut, publie, controle_le, attendu = time.time(), 0, 0, False
    while True:
        t = time.time()
        if essai and t - debut > 45 or t - debut > minutes * 60 and not moment_critique(robot.e, t) or t - debut > (minutes + 12) * 60:
            break
        urgent = False
        try:
            urgent = robot.tour()
            prochaine = robot.prochaine()
            if t - controle_le > 900 and (prochaine is None or prochaine - time.time() > 120):
                controle_le = t
                urgent |= controle.controler(robot.e, sources, t)
        except Exception:  # un tour raté ne doit pas tuer le robot ; l'état garde ce qui a déjà été fait
            traceback.print_exc()
            robot.e["derniere_erreur"] = [int(t), traceback.format_exc().strip().splitlines()[-1][:200]]
        ouvert = any(c["ouverts"] for c in robot.e["comptes"].values())
        cible = robot.prochaine()
        libre = cible is None or cible - time.time() > 30  # enregistrer prend quelques secondes : jamais juste avant un trade
        if not essai and libre and (urgent or attendu or t - publie > (60 if ouvert else 180)):
            attendu = False
            if publier(robot.e):
                publie = t
        attendu |= urgent and not libre
        # un tour toutes les 10 s, et réveil à la seconde exacte de chaque entrée et de chaque sortie
        attente, cible = max(0.5, t + 10 - time.time()), robot.prochaine()
        if cible is not None and cible - time.time() < attente + 5:
            attente = max(0, cible - time.time())
        time.sleep(attente + 0.02)
    if essai:
        e = robot.e
        print({k: len(v) for k, v in e["vus"].items()}, "attente", list(e["attente"]), "\nsources", e["sources"], "\nws", e["ws"], "\ncontroles", e["controles"], e.get("derniere_erreur"))
        assert not e.get("derniere_erreur") and all(x[1] for x in e["controles"]) and len(e["vus"]) == 3
    else:
        publier(robot.e)


if __name__ == "__main__":
    a = sys.argv[1:]
    principal(essai="--essai" in a, minutes=int(a[0]) if a and a[0].isdigit() else 335)
