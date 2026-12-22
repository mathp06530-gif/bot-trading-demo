# Les Tortues (1983) : la stratégie de la vidéo de Leo Trading-Algo

Vidéo : https://youtu.be/y22zAjWOOj0 (« J'ai piqué et robotisé une stratégie qui a rapporté 175 millions »), lue en entier
le 22/12/2026 (sous-titres + images). Le prompt complet du robot est affiché à 7:54, l'en-tête du code à 8:26.

## Les règles exactes

| | Système 1 (celui de la vidéo) | Système 2 |
|---|---|---|
| Entrée (bougies 1 jour terminées) | cassure du plus haut / plus bas 20 jours | 55 jours |
| Sortie, sans objectif de gain | canal opposé 10 jours | 20 jours |
| Filtre | cassure ignorée si la précédente aurait été gagnante ; secours sur la cassure 55 jours | aucun |

Pour les deux : N = ATR 20 jours. 1 unité = la taille où 1N vaut 1 % du compte. Stop à 2N. Une unité de plus tous les 0,5N
gagnés, 4 maximum, et le stop de toutes les unités remonte à 2N de la dernière entrée. Achats et ventes.

La vidéo ne donne pas « le réglage qui change tout » : il est gardé pour une vidéo 2.

## 1. On retrouve son résultat (2018 à mi-2026, 1 % par unité, frais et nuits compris)

| Marché | Vidéo | Nous |
|---|---|---|
| GBP/USD | -73,4 % | -84,7 % |
| EUR/USD | -70,1 % | -82,4 % |
| USD/CAD | -53,4 % | -73,4 % |
| USD/JPY | -17,0 % | -39,0 % |
| Or | -4,6 % | +44,7 % |
| Nasdaq 100 | -78,6 % | -54,3 % |

Même conclusion que lui sauf sur l'or. Prix et frais diffèrent (Yahoo, contrats à terme pour l'or et le Nasdaq, contre CFD VT Markets).
Il compte chaque unité comme un trade (258 sur GBP/USD), nous la position entière (93).

## 2. Plusieurs marchés sur un seul compte (12 unités au plus dans le même sens, règle de 1983)

Risque ramené à 0,25 % par unité : à 1 %, le compte classique est ruiné et les cryptos creusent jusqu'à -89 %.

| Panier | Première période | Deuxième période | Pire creux (2e) |
|---|---|---|---|
| 5 marchés de la vidéo | -42 % (2010-17) | -69 % (2018-26) | -76 % |
| 18 marchés classiques | -66 % (2010-17) | -66 % (2018-26) | -78 % |
| **10 cryptos** | **+890 % (2018-21)** | **+100 % (2022-26)** | **-37 %** |

Système 1 exact, marché par marché en 2e période : 8 cryptos sur 10 gagnantes, 5 marchés classiques sur 18.

## 3. Cryptos 2022-2026 : est-ce solide ?

| Vérification (0,25 % par unité) | Système 1 exact | Système 1, 1 seule unité |
|---|---|---|
| Résultat | +100 % (+15 %/an) | +171 % (+22 %/an) |
| Pire creux | -37 % | -22 % |
| Trades gagnants | 25 % | 36 % |
| Vrai ordre des prix, heure par heure | +95 % | +167 % |
| Frais multipliés par 3 | +71 % | +151 % |
| 20 tirages de prix mélangés | battus 19 fois sur 20 | battus 20 fois sur 20 |
| 2022 / 2023 / 2024 / 2025 / 2026 | -2 / +82 / +10 / -23 / +32 % | +1 / +44 / +39 / -2 / +37 % |

## Limites

- « 1 seule unité » a été repérée en regardant la 2e période. Sur 2018-21, elle gagnait moins (+350 % contre +890 %).
  Son avantage n'est donc pas prouvé.
- Les 10 cryptos sont celles qui sont encore grosses aujourd'hui : celles qui sont mortes ne sont pas dans le test, ce qui l'embellit.
- Les frais sont des hypothèses fixes (`donnees.py`), pas des relevés de courtier.
- Contrats à terme Yahoo : les sauts de prix entre deux échéances faussent un peu les matières premières.

## Fichiers

- `Tortues_1983.mq5` : le robot MetaTrader 5, tous les réglages de la vidéo. Son code a été exécuté hors de MetaTrader, sur les mêmes
  bougies que `strategie.py` : même nombre de trades à 1 près dans 16 essais (4 marchés x 4 réglages, sans frais).
  Il n'a pas encore été compilé dans MetaEditor.
- `strategie.py`, `donnees.py`, `lancer.py` : le banc de test (`python -m labo_tortue.lancer`, 2 minutes). Aucun ordre.
- `test_tortue.py` : chaque règle vérifiée (`python -m pytest labo_tortue`).
