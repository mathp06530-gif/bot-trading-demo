# Labo « scalping crypto ultra rapide, levier x25 » (14/12/2026)

Demande de Mathis : une stratégie de scalping ultra rapide sur toutes les cryptos, levier x25,
« qui a fait ses preuves ». Tout est testé en compte papier, aucun ordre réel.

## Comment on a testé

- **Données** : bougies 1 min des contrats perpétuels Binance (data.binance.vision), 01/2021 → 11/2026,
  10 cryptos (BTC, ETH, SOL, XRP, DOGE, ADA, BNB, LINK, AVAX, LTC), ~3,1 millions de bougies chacune.
  Les bougies 5 min et 15 min sont reconstruites à partir du 1 min : chaque stratégie est jugée
  sur l'unité de temps qu'elle utilise (demande de Mathis).
- **Frais réels MoonX/BYDFi** : 0,02 % par ordre limite (maker), 0,055 % par ordre au marché (taker),
  + glissement 1 pb (BTC/ETH) ou 3 pb (autres) sur les ordres au marché.
- **Ordres limite honnêtes** : rempli seulement si le prix TRAVERSE la limite (pas juste la touche),
  stop compté en premier si stop et objectif tombent dans la même bougie.
- **Apprentissage 2021-2023, examen 2024-2026** (jamais vu pendant le choix des réglages).
- **Anti-triche** : même test sur des prix mélangés (ou un signal décalé de 7 jours). Si ça « marche »
  aussi là-dessus, c'est du hasard.
- Rappel : 1 pb = 0,01 %. Un aller-retour coûte **4 pb** en ordres limite, **~12-14 pb** au marché.

Déjà mesuré avant (pas refait) : labo_heure/ (PR 106-107 : 7 méthodes d'influenceurs EMA/RSI/VWAP/
Supertrend/SMC/Silver Bullet toutes négatives après frais MoonX), labo_binaires/ (PR 112),
labo_forexinvest/ (PR 113), labo_x2/ (PR 114).

## Ce que disent les études publiées

- *The Quarter-Hour Effect* (arXiv 2607.09426, Binance perps 2021-24) : prévisibilité réelle,
  56,6 % de bonnes directions, mais **0,5 pb brut par trade**, soit 10 fois moins que les frais.
- *Short-horizon mean reversion in crypto* (arXiv 2608.21888) : retournement à 15 min réel en crypto,
  **1,3 pb brut au mieux**, « non exploitable après frais », même en maker.
- Les vidéos et scripts « scalping 1 min +20 000 % » (TradingView, YouTube) ne montrent jamais de
  test hors échantillon avec frais.

## Résultats

| Piste (unité) | Réglages testés | Positifs apprentissage ET examen | Verdict |
|---|---|---|---|
| Rebond limite Bollinger / bandes (1 min) | 4 320 | **0** | rejeté |
| Même famille (5 min) | 6 480 | 7 (0,1 %, = hasard ; 2 seulement pas positifs sur prix mélangés) | rejeté |
| Même famille (15 min) | 6 480 | 14 (0,2 %) ; meilleur DOGE positif seulement en 2021 et 2024 | rejeté |
| Filtres : avec tendance 1 h / contre / après cascade de liquidations | inclus ci-dessus | aucun ne sauve la famille | rejeté |
| Flux agresseurs (déséquilibre acheteurs/vendeurs, 1 min) | 10 cryptos x 4 durées | brut 0 à ±2 pb | rejeté |
| BTC entraîne les autres cryptos (lead-lag) | 216 (vrai backtest) | **0** | rejeté |
| Minute du financement (00/08/16 h UTC) | 20 x 4 durées | brut < 1,5 pb à l'examen | rejeté |
| Meilleure minute de l'heure | 10 | examen ~0 pb | rejeté |
| Retournement après cascade de liquidations (bougie géante) | 120 (vrai backtest) | **0** | rejeté |
| Market making (gagner l'écart achat/vente) | 8 cryptos | écart réel 0,02 à 1,7 pb < 4 pb de frais | impossible à ces frais |

Détails :
- **Rebonds en ordres limite** : même AVANT frais, le meilleur réglage 1 min fait -4 pb : quand un ordre
  limite est rempli, c'est souvent parce que le prix continue contre nous (« sélection adverse »).
  Les vrais prix rebondissent un peu plus que les prix mélangés (-8 pb contre -12 pb), donc
  l'effet existe, mais il est plus petit que les frais.
- **BTC entraîne les autres** : en étude d'événement (entrée au prix de clôture de la minute du signal),
  les alts rattrapent BTC (+2 à +28 pb). Mais tout le rattrapage se fait dans les premières secondes :
  en entrant à l'ouverture de la minute suivante, au marché, plus rien (0/216). Seule 2025 était
  positive (quelques grosses journées). C'est un jeu de robots ultra rapides colocalisés.
- **Market making** : écart médian BTC 0,02 pb, ETH 0,03, SOL 0,08, AVAX 0,24, LINK 0,50, DOGE 0,81,
  ADA 1,47, XRP 1,69 pb (bookTicker Binance du 1/3/2024). Pour gagner l'écart il faut payer 0 frais
  ou recevoir des remises : réservé aux teneurs de marché à très gros volume.

## Effet du levier x25 (Monte Carlo, 100 € de départ, 30 jours, vrais trades de l'examen 2024-26)

| Stratégie | Trades / mois | x1 | x5 | x25 |
|---|---|---|---|---|
| Meilleur rebond 1 min (-8 pb/trade) | ~1 900 | il reste ~21 € | ruine 100 % | ruine 100 % |
| Meilleur rebond 15 min (-5,7 pb/trade) | ~240 | médiane 86 € | ruine 29 % | ruine 99,9 % |
| Même 15 min, 1 seul trade par jour x25 | 30 | | | 9 % doublent, 62 % ruinés |

À x25, chaque trade de -8 pb coûte 2 % du compte. Le levier ne crée pas d'avance : il multiplie
les frais. Avec beaucoup de petits trades perdants, la ruine est certaine.

## Conclusion honnête

Aucune stratégie de scalping crypto (1, 5, 15 min) ne tient après les frais MoonX, sur 6 ans et
10 cryptos, ni dans les études publiées, ni dans nos ~17 000 tests. Le problème n'est pas l'idée :
les petites avances existent (0,5 à 5 pb), mais elles sont plus petites que les frais d'un
particulier (4 pb minimum par aller-retour). Les seuls qui gagnent ce jeu paient 0 frais ou
reçoivent des remises (teneurs de marché, gros volumes) et sont plus rapides que la minute.

Ce qui tient déjà et qui est rapide (moins d'1 h) : **acheter dans les 5 min après une annonce
« Binance Will List », revendre après 60 min** (labo_x2, médiane +2,9 %, 62 % gagnants), qui tourne
déjà en robot papier (listings/). C'est le seul « trade rapide » mesuré positif à ce jour.

Pas de robot papier lancé : rien n'a passé l'examen.

## Tour 2 (14/12, demandes de Mathis : « il y a forcément d'autres scalpings », « et sur Coinbase ? », « bougies 15 min à 4 h pour moins de trades »)

| Piste | Test | Résultat | Verdict |
|---|---|---|---|
| **Achat juste après l'ouverture d'une nouvelle paire Coinbase** (la crypto a déjà un perpétuel) | 170 ouvertures 2021-26 (API Coinbase), entrée au marché 1 min après la 1re cotation, sortie 15 min, frais + 10 pb de glissement par côté | 2021-23 : +0,40 %/trade (médiane -0,26 %) ; 2024-26 : **+0,99 %/trade**, médiane +0,32 %, 55 % gagnants ; sans les 5 meilleurs +0,40 % ; témoin (7 jours avant) -0,2 % ; 2025 : 67 ouvertures +1,1 % | **PROMETTEUR** → robot papier (piste C du robot listings) |
| Achat après annonce de listing OKX | 38 annonces seulement (l'API ne remonte qu'à 2025) | 60 min : +0,5 %/trade, 55 % gagnants | trop peu d'historique, à revoir |
| Achat à l'ouverture Upbit (Corée) | 172 ouvertures 2021-26 | la hausse a lieu AVANT (+1,1 % dans l'heure d'avant) ; achat 60 min : médiane -5 % | rejeté |
| Vente à l'ouverture Upbit | mêmes 172 | moyenne +0,6 à +1,2 % mais médiane négative, 47 % gagnants (montagnes russes) | rejeté |
| Chiffres US (emploi, inflation, Fed) : suivre ou contrer la bougie de 8 h 30 / 14 h | 6 cryptos, 108 réglages | 1/108 positif, moins que la minute témoin sans annonce | rejeté |
| Rebonds limite avec frais MEXC (0 % maker, 0,02 % taker) | 1/5/15 min, 19 440 réglages | 1 min : 0 ; 5 et 15 min : aucun réglage tous marchés positif à l'examen | rejeté : même SANS frais, la sélection adverse fait perdre |
| Cassure de volatilité Larry Williams (1 trade/jour) | 10 cryptos, k 0,3-1 | -17 à -24 pb/trade | rejeté |
| Momentum 1re demi-heure → dernière (Wen et al. 2022) | 10 cryptos | -12 à -16 pb | rejeté (disparu) |
| **Cassure de canal 4 h (Donchian 100, stop 2-3 ATR, sortie canal 50)** | 15 min/30 min/1 h/4 h, 96 réglages | 4 h N=100 : examen 2024-26 **+0,4 à +0,5 %/trade** sur 10 cryptos ensemble (prix mélangés -0,4 à -1 %) ; 20 % de gagnants, 2025 négatif ; 15 min-1 h : rien | tient, mais c'est du suivi de tendance de plusieurs jours (pas du scalping) et c'est déjà ce que fait le bot « Élan crypto » 4 h |
| Sniping de memecoins au lancement | études + notre robot papier memecoins | Solidus Labs (2025) : ~98 % des jetons pump.fun = arnaques/pump & dump ; les « snipers » gagnants sont surtout les créateurs eux-mêmes (Pine Analytics) ; notre soldat memecoins papier : 100 € → -22 € en 12 jours (41 gagnants / 115) | rejeté |

Effet du levier sur la cassure 4 h : stop médian à 4,8 % du prix, donc **x25 = liquidation avant le stop** (ruine 100 %). Pour risquer 2 % du compte par trade, il faut un levier effectif de ~x0,4 : médiane après 1 an ≈ 96 €, 19 % de chances de doubler, 52 % de finir perdant.

Conclusion du tour 2 : une seule piste rapide nouvelle à suivre, **l'ouverture Coinbase** (scalp de 15 min, ~4 à 6 occasions par mois en 2025). Elle passe en robot papier, sans ordre, pour la confirmer en direct.

## Fichiers

- `telecharger.py` : bougies 1 min Binance → .npz
- `labo.py` (+ `analyse.py`) : famille rebond en ordres limite, 1/5/15 min, prix mélangés
- `profond.py` : études d'événements microstructure (flux, lead-lag, financement, minute, chocs)
- `suiveur_btc.py`, `choc.py` : vrais backtests des deux pistes les plus prometteuses
- `ecart.py` : écart achat/vente réel (market making)
- `levier.py` : Monte Carlo du levier x1/x5/x25
- `lent.py`, `analyse_lent.py`, `levier_lent.py` : bougies 15 min à 4 h (cassure de canal, Larry Williams, momentum du jour)
- `macro.py` : chiffres US
- `evenements/` : collecte des ouvertures OKX/Coinbase/Upbit (`collecte.py`, `ev_*.json`) et backtest (`etude.py`, `SENS=-1` pour la vente)
- `resultats/` : sorties brutes

Lancer : `python telecharger.py DONNEES && python labo.py DONNEES RES 1` (puis 5, 15) `&& python analyse.py RES`.
