"""Contrôle indépendant : le lendemain, on rejoue chaque signal sur les prix officiels de Binance avec le calcul exact des tests
(entrée à la minute prévue, 0,30 % de frais, financement non compté). Sert à voir si nos prix fictifs sont réalistes, et ce
qu'auraient donné les signaux manqués. N'entre jamais dans le capital."""
from datetime import datetime, timezone

from . import regles as R
from .sources import Indisponible


def rejouer(minutes, t0, g):
    """Résultat net du test pour une ouverture à t0, ou None si les prix manquent."""
    te = t0 // 60 * 60 + g["entree_s"]
    ts = te + g["duree_s"]
    apres = [m for m in minutes if m[0] >= te]
    if not apres or apres[0][0] - te > 180 or minutes[-1][0] < ts:
        return None
    e = apres[0][1]
    pendant = [m for m in apres if m[0] < ts]
    if g["stop"] and max(m[2] / e - 1 if g["sens"] < 0 else 1 - m[3] / e for m in pendant) >= g["stop"]:
        return -g["stop"] - R.GLISSE_STOP - R.FRAIS_TEST
    s = next(m[1] for m in apres if m[0] >= ts)
    return g["sens"] * (s / e - 1) - R.FRAIS_TEST


def controler(etat, src, maintenant):
    """Complète les signaux d'il y a plus d'un jour. Rend True si quelque chose a changé."""
    change = False
    for s in etat["signaux"]:
        if s["piste"] not in ("coree", "coinbase") or s["statut"] not in ("pris", "manque") or "theorique" in s or not s.get("binance"):
            continue
        g = R.PISTES[s["piste"]]
        fin = s["t0"] + g["entree_s"] + g["duree_s"]
        if maintenant < fin + 6 * 3600 or maintenant - s.get("essai", 0) < 3600:
            continue
        s["essai"] = int(maintenant)
        minutes, complet = [], True
        for j in range(int(s["t0"] // 86400), int((fin + 60) // 86400) + 1):
            try:
                d = src.minutes_binance(s["binance"][0], datetime.fromtimestamp(j * 86400, timezone.utc).strftime("%Y-%m-%d"))
            except (Indisponible, OSError, ValueError):
                d = None
            complet &= d is not None
            minutes += d or []
        if not complet and maintenant < fin + 5 * 86400:
            continue  # le fichier du jour n'est pas encore publié
        r = rejouer(minutes, s["t0"], g) if minutes else None
        s["theorique"] = None if r is None else round(100 * r, 3)
        f = next((x for x in etat["comptes"][s["piste"]]["fermes"] if x["id"] == s["id"]), None)
        if f:
            f["controle"] = s["theorique"]
        change = True
    return change
