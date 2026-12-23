"""Même rôle que ../commun.py, avec un cache à part et accès aux prix du premier labo (ANCIEN)."""
import os
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
DEPOT = os.path.dirname(os.path.dirname(ICI))
sys.path[:0] = [ICI, DEPOT]
UNION = os.environ.setdefault("LABO_UNION_CACHE", os.path.join(DEPOT, "labo_union", ".cache"))
ANCIEN = os.environ.get("LABO_EVENEMENTS_CACHE", os.path.join(DEPOT, "labo_evenements", ".cache"))
CACHE = os.environ.get("LABO_PLATEFORMES_CACHE", os.path.join(ICI, ".cache"))
os.makedirs(CACHE, exist_ok=True)
os.chdir(CACHE)
