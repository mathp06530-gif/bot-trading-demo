"""Gemini (gratuit, clé GEMINI_API_KEY) regarde une vidéo YouTube et écrit sa stratégie en règles codables.

Usage : python -m labo_videos.regarder --test        (vérifie juste la clé)
        python -m labo_videos.regarder [max_videos]  (regarde les vidéos pas encore lues de videos.json)
Aucun PC, aucun quota Claude : tout se passe entre GitHub et Google.
"""
import json
import os
import re
import sys
import time

import requests

from .indicateurs import NOMS

ICI = os.path.dirname(__file__)
API = "https://generativelanguage.googleapis.com/v1beta"
CLE = os.environ.get("GEMINI_API_KEY", "")

CONSIGNE = """Tu es un analyste qui transforme une vidéo de trading en règles qu'un ordinateur peut exécuter.
Regarde TOUTE la vidéo (image ET son : graphiques montrés, indicateurs à l'écran, réglages cités).
Réponds UNIQUEMENT en JSON, sans rien inventer : si un détail n'est pas dit ni montré, mets null et explique-le dans "manque".

Format :
{
 "titre": str, "resume": "2-3 phrases en français",
 "a_une_strategie": true/false,   // false si la vidéo ne donne pas de règles précises (motivation, mindset, vlog...)
 "statistiques_annoncees": "ce que l'auteur annonce (taux de réussite, nb de tests, période, marché, frais compris ou non) ou null",
 "notes": {   // LE PLUS DE NOTES POSSIBLE, en français, même si la vidéo n'a pas de stratégie complète
   "regles_exactes": ["chaque règle dite ou montrée, mot pour mot si possible, avec l'instant (mm:ss)"],
   "reglages": ["tous les réglages chiffrés : périodes, multiplicateurs, niveaux, heures, sessions"],
   "marches_et_unites": ["marchés et unités de temps montrés ou conseillés"],
   "gestion_du_risque": ["taille de position, % risqué, stop, objectif, déplacement du stop, prises partielles"],
   "filtres_et_exceptions": ["quand NE PAS trader, cas particuliers, conditions de marché à éviter"],
   "exemples_montres": ["chaque trade montré : date si visible, marché, entrée, stop, sortie, gagné/perdu"],
   "erreurs_a_eviter": ["chaque erreur, piège, mauvais setup ou faute de débutant cité, et comment l'éviter en règle précise"],
   "conseils_generaux": ["psychologie, discipline, erreurs à éviter"],
   "idees_a_tester": ["toute idée testable même vague, reformulée de façon précise"]
 },
 "strategies": [ {
   "nom": str,
   "marches_montres": [str], "unite_de_temps": "1m"|"5m"|"15m"|"30m"|"1h"|"4h"|"1d",
   "achat": [CONDITION...], "vente": [CONDITION...],      // toutes les conditions doivent être vraies (ET)
   "stop": STOP, "objectif": OBJECTIF,
   "sortie_achat": [CONDITION...], "sortie_vente": [CONDITION...],   // sorties sur signal, [] si aucune
   "duree_max_bougies": int|null,
   "levier_conseille": int|null,
   "fidelite": 1-5,   // 5 = les règles ci-dessus sont exactement celles de la vidéo
   "manque": "ce qui n'a pas pu être traduit (jugement visuel, figures, news...)"
 } ]
}
CONDITION = {"a": EXPR, "op": ">"|"<"|"croise_au_dessus"|"croise_au_dessous", "b": EXPR}
EXPR = un nombre, ou {"ind": NOM, "n": int, ...réglages, "decalage": nb de bougies en arrière (0 = bougie qui vient de fermer)}
NOM parmi : """ + ", ".join(NOMS) + """
  réglages : ema/sma/rsi/atr/adx/plus_haut/plus_bas/volume_moyen/stoch_k/stoch_d -> n ;
  macd, macd_signal, macd_histo -> rapide, lente, signal ; bb_haut/bb_bas/bb_milieu -> n, k ;
  supertrend_sens (+1 haussier / -1 baissier), supertrend_ligne -> n, mult ;
  plus_haut / plus_bas = extrême des n bougies AVANT la bougie en cours (cassure : close > plus_haut).
STOP = {"type": "atr", "n": int, "mult": float} | {"type": "pct", "valeur": float} |
       {"type": "extreme", "n": int}  (plus bas des n dernières bougies pour un achat, plus haut pour une vente) |
       {"type": "niveau", "expr": EXPR}
OBJECTIF = {"type": "rr", "valeur": float} | {"type": "pct", "valeur": float} | {"type": "aucun"}
"""


EPUISES = os.environ.get("GEMINI_EPUISES", "/tmp/gemini_epuises.txt")


def _post(url, corps):
    """429 = quota : un seul nouvel essai (au cas où c'est la limite par minute).
    503/500 = Google surchargé : on attend et on réessaie quelques fois."""
    for i in range(4):
        try:
            r = requests.post(url, params={"key": CLE}, json=corps, timeout=900)
        except requests.RequestException:
            time.sleep(30)
            continue
        if r.status_code == 429 and i == 0:
            time.sleep(65)
            continue
        if r.status_code in (500, 503) and i < 3:
            time.sleep(40 * (i + 1))
            continue
        return r
    return r


def modeles():
    """Les modèles « flash » gratuits, du plus récent au plus ancien : chacun a son propre quota gratuit,
    donc quand l'un est épuisé pour la journée, on passe au suivant."""
    if os.environ.get("GEMINI_MODELE"):
        return [os.environ["GEMINI_MODELE"]]
    r = requests.get(f"{API}/models", params={"key": CLE, "pageSize": 200}, timeout=60)
    r.raise_for_status()
    noms = [m["name"] for m in r.json().get("models", [])
            if "generateContent" in m.get("supportedGenerationMethods", [])
            and re.fullmatch(r"models/gemini-[\d.]+-flash(-lite)?", m["name"])]
    noms.sort(key=lambda n: ([int(x) for x in re.findall(r"\d+", n)], "lite" not in n), reverse=True)
    return noms or ["models/gemini-2.5-flash"]


def regarder(video_id, nom_modele):
    corps = {
        "contents": [{"parts": [
            # 1 image toutes les 4 s en basse résolution (+ le son) : ~3x moins de jetons par vidéo,
            # donc beaucoup plus de vidéos dans le quota gratuit. Le son porte l'essentiel des règles.
            {"file_data": {"file_uri": f"https://www.youtube.com/watch?v={video_id}"},
             "video_metadata": {"fps": 0.25}},
            {"text": CONSIGNE}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0,
                             "mediaResolution": "MEDIA_RESOLUTION_LOW"},
    }
    r = _post(f"{API}/{nom_modele}:generateContent", corps)
    if r.status_code == 400:  # modèle qui refuse le réglage d'images/seconde : on réessaie sans
        corps["contents"][0]["parts"][0].pop("video_metadata", None)
        r = _post(f"{API}/{nom_modele}:generateContent", corps)
    if r.status_code != 200:
        return {"erreur": f"{r.status_code} {r.text[:300]}"}
    texte = "".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"])
    try:
        fiche = json.loads(texte)
        if isinstance(fiche, list):  # parfois Gemini renvoie [ {...} ]
            fiche = next((x for x in fiche if isinstance(x, dict)), {"erreur": "réponse vide"})
        return fiche
    except json.JSONDecodeError:
        return {"erreur": "réponse non JSON", "brut": texte[:2000]}


def main():
    if not CLE:
        sys.exit("Pas de clé : ajoute le secret GitHub GEMINI_API_KEY.")
    epuises = set(open(EPUISES).read().split()) if os.path.exists(EPUISES) else set()
    liste = [m for m in modeles() if m not in epuises]
    print("Modèles encore disponibles aujourd'hui :", ", ".join(liste) or "aucun")
    if not liste:
        print("Tous les quotas gratuits du jour sont épuisés : la suite demain.")
        sys.exit(0)
    nom = liste.pop(0)
    if "--test" in sys.argv:
        r = _post(f"{API}/{nom}:generateContent", {"contents": [{"parts": [{"text": "Réponds juste : OK"}]}]})
        print("Test de la clé :", r.status_code, r.text[:200].replace("\n", " "))
        sys.exit(0 if r.status_code in (200, 429) else 1)  # 429 = quota du jour épuisé, la clé marche quand même
    maxi = int(next((a for a in sys.argv[1:] if a.isdigit()), "5"))
    videos = json.load(open(os.path.join(ICI, "videos.json")))
    # D'abord scalping / crypto / levier, puis les stratégies testées, puis tout le reste.
    motif = re.compile(r"scalp|crypto|bitcoin|btc|leverage|1 min|5 min|minute", re.I)
    motif2 = re.compile(r"strateg|tested|indicator|macd|rsi|ema|moving average|setup|pattern|win rate", re.I)
    videos.sort(key=lambda v: (not motif.search(v["titre"]), not motif2.search(v["titre"])))
    faites = 0
    fin = time.time() + 60 * float(os.environ.get("LIMITE_MINUTES", "150"))
    for v in videos:
        if time.time() > fin:
            print("Temps du tour écoulé : la suite au prochain passage.")
            break
        chemin = os.path.join(ICI, "fiches", v["id"] + ".json")
        if os.path.exists(chemin) or faites >= maxi:
            continue
        print("Regarde", v["id"], v["titre"])
        fiche = regarder(v["id"], nom)
        while "erreur" in fiche and fiche["erreur"][:3] in ("429", "500", "503") and liste:
            if fiche["erreur"][:3] == "429":
                print(f"  -> quota gratuit de {nom} épuisé pour aujourd'hui, modèle suivant")
                open(EPUISES, "a").write(nom + "\n")
            else:
                print(f"  -> {nom} surchargé chez Google, modèle suivant")
            nom = liste.pop(0)
            fiche = regarder(v["id"], nom)
        if "erreur" in fiche and fiche["erreur"][:3] in ("429", "500", "503"):
            if fiche["erreur"][:3] == "429":
                open(EPUISES, "a").write(nom + "\n")
            print("  -> plus de modèle disponible pour l'instant : la suite au prochain passage.", fiche["erreur"][:150])
            break
        fiche.update(video_id=v["id"], titre_youtube=v["titre"], chaine=v["chaine"], modele=nom,
                     lu_le=time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime()))
        json.dump(fiche, open(chemin, "w"), ensure_ascii=False, indent=1)
        print("  ->", fiche.get("erreur") or f"{len(fiche.get('strategies') or [])} stratégie(s)")
        faites += 1
        time.sleep(10)


if __name__ == "__main__":
    main()
