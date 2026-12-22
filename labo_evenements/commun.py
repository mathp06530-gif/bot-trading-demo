"""Chemins communs : les scripts travaillent dans le dossier de cache, le code du dépôt reste importable."""
import os
import sys

DEPOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, DEPOT)
os.environ.setdefault("LABO_UNION_CACHE", os.path.join(DEPOT, "labo_union", ".cache"))
UNION = os.environ["LABO_UNION_CACHE"]
CACHE = os.environ.get("LABO_EVENEMENTS_CACHE", os.path.join(DEPOT, "labo_evenements", ".cache"))
os.makedirs(CACHE, exist_ok=True)
os.chdir(CACHE)
