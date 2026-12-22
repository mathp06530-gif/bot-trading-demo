# Les Tortues sur l'or seul (22/12/2026)

Règles exactes de la vidéo (Système 1), 1 % par unité, 4 unités au plus. Vrais prix XAU/USD minute par minute (HistData, 2009 à mi-novembre 2026),
jour coupé à 17 h à New York comme sur MetaTrader. Frais supposés : écart 0,015 %, nuit 6 %/an à l'achat, 1 %/an à la vente.

## Résultat

| Période | Stratégie | Pire creux | Trades (gagnants) | Or acheté et gardé, sans frais (creux) | Or gardé en CFD |
|---|---|---|---|---|---|
| Période de la vidéo, 2018 à juin 2026 | **+92 %** | -56 % | 80 (28 %) | +205 % (-26 %) | +122 % |
| 2018 à mi-nov. 2026 | +65 % | -56 % | 83 (28 %) | +195 % (-28 %) | +105 % |
| 2010-2017 | **-27 %** | -38 % | 71 (23 %) | +16 % (-45 %) | -42 % |
| Tout, 2010-2026 | +21 % | -56 % | 154 (25 %) | +246 % (-45 %) | +83 % |

Par année : 2010 -24, 2011 +11, 2012 +8, 2013 +3, 2014 -1, 2015 -15, 2016 +20, 2017 -23,
2018 +22, 2019 +11, 2020 -3, 2021 -23, 2022 +3, 2023 -14, 2024 +26, 2025 +53, 2026 -5 (en %).

## Est-ce solide ?

- Prix mélangés (200 tirages) : la stratégie bat 84 % des tirages sur 2018-2026 et 57 % sur 2010-2017. Il faudrait 95 %. Pas prouvé.
- Tout le gain vient des achats, pendant la hausse de l'or. Les ventes perdent sur les deux périodes.
- Les frais de nuit décident de tout (2018 à juin 2026) : 0 frais +228 %, notre hypothèse +92 %, frais doublés +11 %.
- L'ordre réel des prix dans la journée ne change rien ; jour coupé à minuit UTC : +85 % au lieu de +92 %.

## Pourquoi la vidéo affiche -4,6 %

On compte presque les mêmes trades : 246 unités ici, 239 chez lui. L'écart vient donc sans doute des coûts. Avec environ
14 à 15 %/an de frais de nuit à l'achat, on retombe sur son résultat. Explication probable, non vérifiée : MetaTrader applique
les frais de nuit d'aujourd'hui à tout l'historique, alors que l'or valait deux à trois fois moins en 2018.

## Variantes (1 % par unité)

| Variante | 2010-2017 | 2018-nov. 2026 | Pire creux 2018-26 |
|---|---|---|---|
| Système 1 exact | -27 % | +65 % | -56 % |
| Système 1, achats seulement | -12 % | +157 % | -35 % |
| Système 1, 1 seule unité | +1 % | +27 % | -17 % |
| Système 1 sans filtre | -49 % | +98 % | -56 % |
| Système 2 (55 j / 20 j) | -11 % | +290 % | -59 % |

Aucune ne gagne vraiment sur 2010-2017 et ne passe donc le contrôle des deux périodes.

## Avec 100 €

- Capital.com démo a déjà accepté des ordres de 0,01 once sur l'or. Avec N autour de 120 $, 1 unité à 1 % vaut environ 0,009 once :
  il faut prendre 0,01, soit environ 2 € perdus si le stop saute avec une seule unité, environ 5 € avec quatre.
- MetaTrader 5 : lot minimum habituel 0,01 lot = 1 once. Il faut environ 12 000 $ pour respecter le 1 %.
