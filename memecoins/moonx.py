"""Connexion à MoonX (serveur MCP https://api.moon-x.io/mcp) pour la section RÉEL du soldat memecoins.

SÉCURITÉ (dépôt public) :
  - le jeton MoonX n'est JAMAIS écrit dans le code ni dans un fichier : il est lu dans le secret GitHub
    MOONX_MCP_TOKEN, et GitHub le masque dans les journaux ;
  - aucun ordre réel ne part tant que MOONX_REEL ne vaut pas "oui" (voir soldat.py). Par défaut : "non".

Lancé seul (python -m memecoins.moonx), il fait la DÉCOUVERTE en lecture seule : il liste les outils que
MoonX propose (noms, descriptions, paramètres) dans docs/armee/moonx_outils.json, sans rien acheter.
"""
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import requests

ADRESSE = "https://api.moon-x.io/mcp"
SORTIE = Path(__file__).resolve().parent.parent / "docs" / "armee" / "moonx_outils.json"


class ErreurMoonX(Exception):
    pass


class MoonX:
    def __init__(self, jeton: str | None = None):
        brut = (jeton or os.getenv("MOONX_MCP_TOKEN", "")).strip().strip('"').strip("'")
        # accepte aussi le lien complet collé par erreur (https://api.moon-x.io/mcp?token=...)
        if "token=" in brut:
            brut = brut.split("token=", 1)[1].split("&", 1)[0]
        self.jeton = brut.strip()
        self.forme = ("commence par mcp_" if self.jeton.startswith("mcp_") else "ne commence PAS par mcp_") + f", {len(self.jeton)} caractères"
        if not self.jeton:
            raise ErreurMoonX("Secret MOONX_MCP_TOKEN absent : MoonX n'est pas branché.")
        self.http = requests.Session()
        self.http.headers.update({"Content-Type": "application/json",
                                  "Accept": "application/json, text/event-stream"})
        self.numero = 0
        self.session = None

    def _envoyer(self, methode, params=None, notification=False):
        corps = {"jsonrpc": "2.0", "method": methode}
        if params is not None:
            corps["params"] = params
        if not notification:
            self.numero += 1
            corps["id"] = self.numero
        entetes = {"Mcp-Session-Id": self.session} if self.session else {}
        try:
            r = self.http.post(ADRESSE, params={"token": self.jeton}, json=corps, headers=entetes, timeout=40)
        except requests.RequestException as e:
            # ne jamais afficher l'adresse complète (elle contient le jeton)
            raise ErreurMoonX(f"MoonX injoignable ({type(e).__name__})") from None
        if r.headers.get("Mcp-Session-Id"):
            self.session = r.headers["Mcp-Session-Id"]
        if r.status_code >= 400:
            raise ErreurMoonX(f"{methode} -> {r.status_code} : {r.text[:300].replace(self.jeton, '***')}")
        if notification or not r.text.strip():
            return {}
        if "text/event-stream" in r.headers.get("Content-Type", ""):
            messages = [json.loads(l[5:]) for l in r.text.splitlines() if l.startswith("data:") and l[5:].strip()]
            rep = next((m for m in messages if m.get("id") == corps.get("id")), messages[-1] if messages else {})
        else:
            rep = r.json()
        if "error" in rep:
            raise ErreurMoonX(f"{methode} : {json.dumps(rep['error'], ensure_ascii=False)[:300]}")
        return rep.get("result", {})

    def connexion(self):
        info = self._envoyer("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                            "clientInfo": {"name": "armee-de-bots", "version": "1.0"}})
        self._envoyer("notifications/initialized", notification=True)
        return info

    def outils(self):
        liste, curseur = [], None
        while True:
            rep = self._envoyer("tools/list", {"cursor": curseur} if curseur else {})
            liste += rep.get("tools", [])
            curseur = rep.get("nextCursor")
            if not curseur:
                return liste

    def appeler(self, nom, arguments):
        rep = self._envoyer("tools/call", {"name": nom, "arguments": arguments})
        if rep.get("isError"):
            raise ErreurMoonX(f"{nom} : {json.dumps(rep.get('content'), ensure_ascii=False)[:300]}")
        if rep.get("structuredContent") is not None:
            return rep["structuredContent"]
        textes = [c.get("text", "") for c in rep.get("content", []) if c.get("type") == "text"]
        try:
            return json.loads(textes[0]) if len(textes) == 1 else textes
        except ValueError:
            return textes


def decouverte():
    """Lecture seule : liste ce que MoonX permet de faire. Aucun ordre."""
    resultat = {"date": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")}
    try:
        mx = MoonX()
        info = mx.connexion()
        resultat["serveur"] = info.get("serverInfo", {})
        resultat["outils"] = [{"nom": o.get("name"), "description": (o.get("description") or "")[:500],
                               "parametres": o.get("inputSchema", {})} for o in mx.outils()]
        resultat["statut"] = f"Connecté : {len(resultat['outils'])} outils disponibles."
    except ErreurMoonX as e:
        resultat["statut"] = str(e)
        if "mx" in locals():
            resultat["forme_du_jeton"] = mx.forme   # jamais le jeton lui-même
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(json.dumps(resultat, indent=1, ensure_ascii=False))
    print(resultat["statut"])
    for o in resultat.get("outils", []):
        print(f"- {o['nom']} : {o['description'][:150]}")


if __name__ == "__main__":
    decouverte()
