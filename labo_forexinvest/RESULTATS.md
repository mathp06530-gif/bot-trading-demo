# Stratégie « 87 % de WIN RATE (copie/colle) » — Forex Invest (13/12/2026)

Vidéo : https://youtu.be/6KR4Zge0MaY (16 min 56), regardée en entier sur le PC de Mathis : voix, dessins,
écrans TradingView (marché, unité, date en bas de l'écran). Labo seulement, **aucun ordre**.

## Ce que montre la vidéo

| | Ce qui est dit / montré |
|---|---|
| Marchés | **GBP/USD** (exemple vendeur, ven. 27/12/2024 vers 9 h heure de Paris) et **EUR/USD** (exemple acheteur, 20/12/2024 vers 19 h), données FXCM. « Utilisable sur tous les marchés. » |
| Unités | 30 min pour la tendance et les zones, 5 min pour mieux voir la liquidité, **1 min pour l'entrée** |
| Règles affichées à l'écran | 1. identifier la tendance · 2. identifier une zone de liquidité · 3. identifier une demand ou une supply · 4. attendre un BOS |
| Tendance | baissière = on a cassé le dernier bas ; range = on ne trade pas ; toujours dans le sens de la tendance |
| Liquidité | EQH/EQL (hauts/bas égaux), supports, résistances ; « si on n'a pas de liquidité, ça ne sert à rien de rentrer » |
| Zone | supply/demand = « la dernière mèche du mouvement » en 30 min ; initiale (origine du mouvement) ou intermédiaire ; « on peut trader toutes les supply » |
| Entrée | le prix revient dans la zone → passer en 1 min → attendre la cassure de structure (BOS) → entrer |
| Stop | au-dessus de la dernière structure 1 min (« mouvement de liquidation », conseillé) ou au-dessus de la zone (variante « encore plus sûre ») |
| Objectif | bas/haut de la structure 30 min, **minimum 1 pour 3** (il montre 3,95 R, 4,95 R, ~6 R) |
| Horaires | aucun |
| Preuve du 87 % | **aucune** : 2 exemples choisis en mode replay, 0 statistique. Il dit lui-même que ce n'est « pas une stratégie pour en faire un métier ». La description renvoie vers son mentorat payant. |

Le code (`strategie.py`) recopie ces règles ; ce que la vidéo ne chiffre pas (taille des fractales, « égaux »
= écart < 0,15 ATR, 8 h max pour le BOS…) est écrit en tête du fichier et a été fixé **avant** de regarder les
résultats.

## Test

- Bougies 1 min HistData.com (gratuites), **EUR/USD et GBP/USD, janvier 2015 → mi-novembre 2026** (11,9 ans).
- Spread Capital.com payé à l'entrée et à la sortie (EUR/USD 0,7 pip, GBP/USD 1,2 pip) + 0,2 pip de glissement
  sur les stops ; stop compté en premier si stop et objectif sont touchés dans la même minute.
- Variantes choisies sur 2015-2020, jugées sur 2021-2023 et 2024-2026 (jamais vues).
- Contrôle anti-triche : même code sur des **prix mélangés** (mêmes bougies 1 min, ordre tiré au hasard dans
  chaque semaine). Si la stratégie ne fait pas mieux que ça, elle ne lit rien de réel.

## Résultats — copie exacte (stop sur la structure, liquidité = hauts/bas égaux, 1 pour 3 minimum)

| Marché | Trades (11,9 ans) | Gagnants | Moyenne par trade | Total |
|---|---|---|---|---|
| EUR/USD | 1 464 | **14,8 %** | -0,15 R | -221 R |
| GBP/USD | 1 322 | **13,4 %** | -0,25 R | -336 R |

Avec 1 % de risque par trade, ça fait environ **-18 % (EUR/USD) à -28 % (GBP/USD) par an**. Chaque année de 2015 à 2026
est négative sur GBP/USD ; EUR/USD n'a que 2 années positives sur 12 (2017, 2022).

Pourquoi : le stop « mouvement de liquidation » est minuscule (4,8 pips en EUR/USD, 6,9 en GBP/USD), donc le
prix le touche presque toujours avant d'aller chercher 3 R ou plus. Un taux de 87 % avec un objectif de 3 R
voudrait dire +2,5 R par trade en moyenne : aucun réglage n'en approche.

## Toutes les variantes (fichier `resultats/variantes.csv`)

- Stop au-dessus de la zone (variante « plus sûre ») : 9 à 19 % de gagnants, négatif après frais sur les
  2 marchés (seul EUR/USD 2021-23 positif : +0,09 R, puis -0,16 R sur 2024-26).
- Liquidité « simple » (un seul point suffit) : pire partout.
- **Sans aucun frais**, la copie exacte fait -0,04 à +0,06 R (EUR/USD) et -0,08 à -0,19 R (GBP/USD) :
  il n'y a pas d'avance cachée que le spread mangerait.
- **Prix mélangés** : 14-20 % de gagnants et -0,11 à +0,11 R, donc **pareil que les vrais prix**. Les zones,
  la liquidité et le BOS ne trouvent rien de plus que le hasard.
- Pistes d'amélioration testées en plus (objectif 1 R ou 2 R au lieu de 3 R, seulement Londres + New York
  7-17 h UTC) : la meilleure sur 2015-20 (GBP/USD Londres/NY 1 pour 3 : +0,16 R sans frais) tombe à
  -0,21 R sur 2021-26, et fait moins bien que les prix mélangés sur la même période (+0,21 R).

## Verdict

0 version solide : pas de robot démo. La stratégie de la vidéo, recopiée telle qu'il l'explique, gagne
environ 1 trade sur 7, pas 87 %, et perd après frais sur les 2 marchés qu'il montre, sur 12 ans.

Reproduire : `DOSSIER=donnees_histdata bash labo_forexinvest/telecharger.sh EURUSD 2015` (etc. pour chaque année
et chaque paire), puis `python labo_forexinvest/labo.py donnees_histdata`.
