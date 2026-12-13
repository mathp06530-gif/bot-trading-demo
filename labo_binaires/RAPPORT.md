# Labo « options binaires 90-100 % » (13/12/2026)

**Verdict : aucune stratégie n'approche 90 %. Le maximum mesuré hors échantillon est ~58 %.** Les articles ne
donnent aucun chiffre vérifiable (Traders Union : aucun réglage ; les autres : réglages partiels, 0 backtest).
Une seule piste dépasse le seuil de rentabilité d'une option binaire de façon stable : « Canaux calmes » sur
BTC/ETH en 5 min (voir plus bas). En CFD avec frais réels : 0 stratégie positive.

Données : bougies 1 min Binance janv. 2020 -> nov. 2026 (EUR/USD = paire EURUSDT de Binance, BTC, ETH).
Réglage choisi sur 2020-2022 SEULEMENT, puis jugé tel quel sur 2023-2026 (jamais vu).
Seuil de rentabilité d'une option binaire : 55,6 % de réussite si le paiement est de 80 %, 54,1 % à 85 %.
« Gain binaire » = gain moyen par mise de 1 € avec un paiement de 85 %. « CFD net » = mouvement moyen moins le
spread Capital.com approximatif (EURUSD 0,6 pb, BTC 6 pb, ETH 10 pb ; 1 pb = 0,01 %).

| Marché | Stratégie | Variante choisie (2020-22) | Réussite 2020-22 | Réussite 2023-26 (trades) | Entrée 1 min en retard | Prix mélangés | Gain binaire 85 % | CFD net pb | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| EURUSDT | Triple confirmation (div. RSI + volatilité + bougie) | S1 div10 vol>1.3 tout exp5 | 47.98 % | **53.85 %** (2455) | 56.06 % | 48.84 % | -0.004 € | -0.39 | vrai petit avantage, sous le seuil binaire |
| EURUSDT | Keltner + RSI, 13-17 h UTC | S2 keltner2.0 rsi70 exp30 | 60.15 % | **50.02 %** (28965) | 49.98 % | 50.29 % | -0.075 € | -0.2 | rien |
| EURUSDT | Fibonacci à l'ouverture Londres / New York | S3 fibo0.618 Londres exp15 | 56.0 % | **45.2 %** (750) | 46.51 % | 50.79 % | -0.164 € | -1.28 | rien |
| EURUSDT | Pic de volume + déséquilibre (« 100 % ») | S4 volume>5x contre exp30 | 58.0 % | **46.19 %** (29897) | 46.8 % | 50.1 % | -0.145 € | -1.03 | rien |
| EURUSDT | IQ Option RSI + Centre de gravité | S5 RSI+COG 15 1m exp15 | 53.04 % | **42.83 %** (2580) | 45.65 % | 49.37 % | -0.208 € | -0.87 | rien |
| EURUSDT | IQ Option Canaux calmes (ADX + RSI) | S6 ADX<30+RSI 1m exp15 | 60.99 % | **51.66 %** (13102) | 49.3 % | 50.07 % | -0.044 € | -0.66 | rien |
| EURUSDT | IQ Option Vortex + TSI | S7 Vortex+TSI 1m exp5 | 38.42 % | **42.07 %** (41072) | 50.96 % | 49.92 % | -0.222 € | -0.68 | rien |
| EURUSDT | Pocket Option Bollinger + RSI 1 min | S8 Bollinger+RSI50 1m exp5 | 40.62 % | **36.47 %** (59469) | 48.39 % | 50.11 % | -0.325 € | -0.95 | rien |
| EURUSDT | « Stratégie 90 % » MM20 + RSI + avalement | S10 MM20+RSI+avalement 1m exp15 | 39.2 % | **41.84 %** (937) | 50.64 % | 49.3 % | -0.226 € | -0.72 | rien |
| BTCUSDT | Triple confirmation (div. RSI + volatilité + bougie) | S1 div20 vol>1.0 tout exp15 | 56.19 % | **53.45 %** (3860) | 52.54 % | 50.24 % | -0.011 € | -5.76 | vrai petit avantage, sous le seuil binaire |
| BTCUSDT | Keltner + RSI, 13-17 h UTC | S2 keltner2.0 div14 exp5 | 60.31 % | **55.71 %** (6609) | 54.74 % | 51.29 % | +0.031 € | -5.72 | juste au-dessus du seuil à 85 % |
| BTCUSDT | Fibonacci à l'ouverture Londres / New York | S3 fibo0.618 NY exp5 | 54.39 % | **52.18 %** (985) | 55.17 % | 51.6 % | -0.035 € | -6.43 | vrai petit avantage, sous le seuil binaire |
| BTCUSDT | Pic de volume + déséquilibre (« 100 % ») | S4 volume>3x contre exp30 | 54.44 % | **54.02 %** (64548) | 53.43 % | 50.19 % | -0.001 € | -5.27 | vrai petit avantage, sous le seuil binaire |
| BTCUSDT | IQ Option RSI + Centre de gravité | S5 RSI+COG 20 1m exp5 | 55.35 % | **54.86 %** (8089) | 53.5 % | 49.76 % | +0.015 € | -5.53 | vrai petit avantage, sous le seuil binaire |
| BTCUSDT | IQ Option Canaux calmes (ADX + RSI) | S6 ADX<30+RSI 1m exp5 | 58.26 % | **54.43 %** (43073) | 54.32 % | 50.04 % | +0.007 € | -5.79 | juste au-dessus du seuil à 85 % |
| BTCUSDT | IQ Option Vortex + TSI | S7 Vortex+TSI 1m exp1 | 49.6 % | **50.23 %** (61752) | 49.87 % | 49.88 % | -0.071 € | -5.94 | rien |
| BTCUSDT | Pocket Option Bollinger + RSI 1 min | S8 Bollinger+RSI50 1m exp5 | 53.29 % | **52.37 %** (108649) | 52.3 % | 50.05 % | -0.031 € | -5.87 | vrai petit avantage, sous le seuil binaire |
| BTCUSDT | « Stratégie 90 % » MM20 + RSI + avalement | S10 MM20+RSI+avalement 1m exp15 | 50.26 % | **50.5 %** (1596) | 50.38 % | 49.3 % | -0.066 € | -6.38 | rien |
| ETHUSDT | Triple confirmation (div. RSI + volatilité + bougie) | S1 div20 vol>1.0 tout exp30 | 54.88 % | **53.49 %** (3156) | 54.06 % | 49.98 % | -0.010 € | -10.98 | vrai petit avantage, sous le seuil binaire |
| ETHUSDT | Keltner + RSI, 13-17 h UTC | S2 keltner2.0 div14 exp5 | 56.14 % | **55.37 %** (5023) | 55.52 % | 49.12 % | +0.024 € | -10.09 | juste au-dessus du seuil à 85 % |
| ETHUSDT | Fibonacci à l'ouverture Londres / New York | S3 fibo0.5 Londres exp30 | 54.71 % | **47.45 %** (1077) | 47.96 % | 50.93 % | -0.122 € | -13.37 | rien |
| ETHUSDT | Pic de volume + déséquilibre (« 100 % ») | S4 volume>5x contre exp30 | 53.16 % | **54.45 %** (22976) | 54.02 % | 50.31 % | +0.007 € | -10.18 | vrai petit avantage, sous le seuil binaire |
| ETHUSDT | IQ Option RSI + Centre de gravité | S5 RSI+COG 20 1m exp5 | 53.66 % | **54.03 %** (6692) | 53.76 % | 49.45 % | -0.000 € | -10.23 | vrai petit avantage, sous le seuil binaire |
| ETHUSDT | IQ Option Canaux calmes (ADX + RSI) | S6 ADX<30+RSI 5m exp30 | 57.1 % | **57.5 %** (7051) | 56.71 % | 49.86 % | +0.064 € | -10.18 | au-dessus du seuil à 80 % |
| ETHUSDT | IQ Option Vortex + TSI | S7 Vortex+TSI 1m exp1 | 50.47 % | **49.7 %** (63811) | 49.38 % | 50.08 % | -0.081 € | -9.94 | rien |
| ETHUSDT | Pocket Option Bollinger + RSI 1 min | S8 Bollinger+RSI50 1m exp5 | 52.24 % | **52.27 %** (119553) | 52.3 % | 49.99 % | -0.033 € | -10.06 | vrai petit avantage, sous le seuil binaire |
| ETHUSDT | « Stratégie 90 % » MM20 + RSI + avalement | S10 MM20+RSI+avalement 1m exp15 | 54.08 % | **50.62 %** (1205) | 50.33 % | 49.9 % | -0.064 € | -11.03 | rien |

## Les 10 meilleures réussites 2023-2026, toutes variantes confondues (choisies APRÈS coup, donc optimistes)

| Réussite | Marché | Variante | Trades |
|---|---|---|---|
| 58.34 % | ETHUSDT | S6 ADX<30+RSI 5m exp15 | 7048 |
| 57.64 % | BTCUSDT | S6 ADX<30+RSI 5m exp15 | 7201 |
| 57.54 % | ETHUSDT | S6 ADX<30+RSI 5m exp5 | 7042 |
| 57.5 % | ETHUSDT | S6 ADX<30+RSI 5m exp30 | 7051 |
| 57.49 % | EURUSDT | S6 ADX<30+RSI 1m exp1 | 9757 |
| 56.76 % | BTCUSDT | S6 ADX<30+RSI 5m exp5 | 7190 |
| 56.75 % | BTCUSDT | S6 ADX<30+RSI 5m exp30 | 7200 |
| 56.22 % | EURUSDT | S4 volume>5x suivi exp5 | 24872 |
| 56.15 % | EURUSDT | S4 volume>3x suivi exp5 | 58680 |
| 56.12 % | ETHUSDT | S5 RSI+COG 20 1m exp15 | 6709 |

## Seule piste qui tient : IQ Option « Canaux calmes » en bougies 5 min sur BTC et ETH

Règle : ADX 20 sous 30 (marché calme) ; le RSI 14 passe sous 30 -> CALL, passe au-dessus de 70 -> PUT ; expiration 15 min.
Réussite par année (calculée à part le 13/12, même code) :

| Marché | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Mois gagnants (paiement 85 %) | Trades/mois |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 60,0 | 55,6 | 57,3 | 60,1 | 56,1 | 56,1 | 58,8 | 77 % | ~147 |
| ETH | 56,5 | 54,8 | 57,7 | 59,7 | 57,8 | 57,8 | 58,3 | 78 % | ~151 |

Tient avec 1 min de retard à l'entrée, retombe à 50 % sur prix mélangés. MAIS le mouvement moyen est minuscule :
en CFD chez Capital.com le spread mange tout (-5 à -10 pb par trade). L'avantage n'existe donc QUE si on est payé
en tout-ou-rien (option binaire) avec un paiement >= 85 %, sur un flux de prix proche de Binance. Les options
binaires sont interdites aux particuliers dans l'UE : à suivre en papier seulement.

