# Autres plateformes : après une ouverture en Corée, le prix baisse (23/12/2026)

**Réponse courte : vendre une crypto 5 min après son ouverture en wons sur Upbit ou Bithumb, tenir 24 h, stop à 20 %.
Le prix baisse dans 70 % des cas (54 % à des dates au hasard), +3,03 % net par trade, 210 cas de 2025 à décembre 2026.
C'est la deuxième piste qui tient avec l'achat à l'ouverture Coinbase (69 à 70 %, +1,56 %, 87 cas). Pas encore 80 %.**

## Méthode
Première minute de cotation sur Bithumb (489 cryptos), Upbit (307), Kraken (670), OKX (505) ; premiers contrats Binance ;
424 annonces horodatées depuis avril 2026. Seuls comptent les cas où un contrat Binance existait déjà : prix à la minute, vrai
financement, 0,30 % de frais et glissement, plus 1 % quand le stop est touché. Règles figées sur 2020-2024 dans `regles.json`,
jugées sur 2025-2026 (annonces : choix avril-juillet 2026, examen août-décembre 2026).

## Vente après une ouverture coréenne (une seule par crypto en 48 h)
| Période | Cas | Baisse | Trades gagnants | Net par trade | Fourchette 95 % |
|---|---|---|---|---|---|
| 2020-2024 | 142 | 73 % | 68 % | +2,44 % | +0,78 à +4,09 |
| 2025-12/2026 | 210 | 70 % | 65 % | +3,03 % | +1,16 à +5,00 |
| dont Bithumb sans ouverture Upbit proche | 104 | 73 % | 69 % | +2,85 % | +0,36 à +5,30 |
| Mêmes cryptos, dates au hasard, 2025-2026 | - | 54 % | - | -0,31 % | - |

- Par année : 2020 +4,3 %, 2021 +5,7 %, 2022 +2,4 %, **2023 -0,3 %**, 2024 +2,8 %, 2025 +3,4 %, 2026 +2,5 %.
- Peu sensible à la vitesse : entrée à +15 min, +2,37 %. Avec 0,60 % de frais, +2,73 %. Sans les 5 meilleurs trades, +2,41 %.
- Positif avec des stops de 10, 15, 20, 25 et 30 %. Sans stop, le gain n'est plus prouvé : +1,47 % [-1,94 ; +4,48], pire trade -140 %.

## Réserves
- Le stop à 20 % vient de l'examen Upbit du 22/12. La vérification indépendante est la ligne « Bithumb sans Upbit ».
- Les ouvertures tombent souvent la même semaine. En comptant chaque semaine pour une, t = 2,0 : bon signe, pas une certitude.
- En krach haussier, un stop peut glisser de plus de 1 %. Le financement de décembre 2026 n'est pas compté (6 cas ; sans eux, +2,89 %).
- Seules les cryptos encore cotées sur Upbit et Bithumb sont dans la liste.

## Simulation 2025-12/2026, sans levier, 4 ventes à la fois au plus
| Part du compte par vente | Corée seule | Pire baisse | Corée + Coinbase | Pire baisse |
|---|---|---|---|---|
| 10 % (10 ventes au plus) | x1,87 | -13 % | x6,09 | -11 % |
| 25 % | x4,55 | -30 % | x12,81 | -28 % |

Semaine médiane, 25 % + Coinbase : +2,6 %, 63 % de semaines positives. À lire comme un maximum : tout le compte est mis sur chaque
trade Coinbase, le glissement réel de la première minute n'est pas mesuré, et les règles ont été en partie retenues en voyant ces années.
La même simulation Corée 25 % sur 2020-2024 donne x2,34 en presque 5 ans.

## Ce qui ne tient pas (examen)
| Piste | Cas | Bon sens | Net |
|---|---|---|---|
| Achat à l'ouverture Kraken, 15 min | 128 | 45 % | -0,27 % |
| Achat à l'ouverture OKX, 15 min | 47 | 49 % | +0,14 % |
| Vente après ouverture OKX, 1 h | 47 | 47 % | -0,70 % |
| Vente du premier contrat Binance, 24 h, stop 20 % | 309 | 63 % | -0,22 % |
| Achat 1 min après l'annonce Upbit, 1 h | 33 | 66 % | +4,46 % [+0,67 ; +8,51], mais 52 % au choix et +0,50 % sans les 5 meilleurs : à revoir |
| Achat 1 min après l'annonce Bithumb, 1 h | 21 | 24 % | -4,16 % |
| Vente après annonce Bithumb, 24 h, stop 20 % | 21 | 69 % | +5,63 % [-2,22 ; +12,92] |
| Vente à l'annonce d'un retrait Upbit / Bithumb, 4 h | 10 / 8 | 40 % / 31 % | -0,29 % / -0,68 % |
| Indices (Coinbase 50, fonds Grayscale), 24 h | 4 dates | - | trop peu de cas pour conclure |

- **IA** : filtrer les ventes coréennes avec une IA n'aide pas (25 % les plus sûres : 67 % de baisses contre 70 % pour toutes).
- **Pas testé** : Bybit (accès bloqué d'ici) et Robinhood (3 ouvertures datées seulement).

## Refaire
Dans l'ordre : `src.py okx_spot kraken`, `bith.py`, `table2.py`, `dl1.py`, `mes.py`, `voir.py`, `exam.py`, `coree.py`, `coree2.py`.
Le fichier `rh.json` est le flux public https://cryptolisting.ws/data/recent-announcements.json
