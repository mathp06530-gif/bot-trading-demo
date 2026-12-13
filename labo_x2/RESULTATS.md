# Labo « x2 en 1 mois » (13/12/2026)

Question de Mathis : transformer 300 € en 600 € ou plus en 1 mois. On a testé les 5 pistes proposées
+ 2 pistes jamais tentées dans le projet, avec les mêmes règles que d'habitude :
frais réels, réglages choisis sur une période puis jugés sur une période jamais vue,
contrôle au hasard / prix mélangés, et pour finir un Monte Carlo sur les vraies fenêtres de 30 jours.
Tout est en papier / labo : **aucun ordre réel**.

Données (gratuites) : taux de financement de 1 025 perpétuels Binance depuis 2020 (data.binance.vision,
y compris les marchés supprimés), bougies journalières spot et perpétuels, metrics 5 min (open interest,
ratios acheteurs/vendeurs) BTC/ETH/SOL depuis 12/2021, 1 980 annonces Binance « nouveaux listings »,
bougies OKX / Gate / KuCoin autour des annonces, 29 séries FRED (devises, indices, pétrole, gaz, taux) depuis 1971.

## Tableau final

| Piste | Verdict | Chiffres hors échantillon |
|---|---|---|
| 1. Portage financement (spot acheté + perpétuel vendu) | Marche mais petit | BTC ou ETH : +3,7 %/an, 91 % de mois positifs, pire baisse -0,3 %. Petites cryptos : **piège** (pertes sur l'écart spot/perp et les suppressions de marché, -8 à -20 %/an) |
| 2. Écarts de prix entre plateformes | Rejetée | 400 relevés de carnets sur 5 plateformes x 10 cryptos : écart exécutable max 0,06 % < 0,2 % de frais. Les écarts visibles sur les bougies (memecoins) ne sont pas exécutables |
| 3a. Vendre un nouveau listing 30 jours | **TIENT** | 68 vrais nouveaux listings : +6,9 %/trade, 71 % gagnants ; 2023-26 : +5,6 %/trade (57 trades). Témoin (vendre BTC/grosses cryptos aux mêmes dates) : -4 % |
| 3b. Acheter juste après l'annonce « Binance Will List » | **Prometteuse** | 50 annonces trouvées sur OKX/Gate/KuCoin. Entrée +5 min, sortie +60 min, 1 % de frais : médiane +2,9 %, 62 % gagnants, pareil 2020-22 et 2023-26. Entrée +10 min : l'avance disparaît |
| 4. Tendance lente 41 marchés (style CTA) | Rejetée (sauf crypto) | 25 marchés classiques avec frais Capital.com : -3 %/an sur 2000-26. Crypto seule (16 cryptos) : +10 %/an, pire baisse -42 % |
| 5. Open interest, ratios comptes / gros traders, volume agressif | Rejetée | 42 tests (7 idées x 2 horizons x 3 cryptos) : 1 seul passe (BTC 24 h « trop de comptes acheteurs → vendre ») = ce que le hasard donne sur 42 essais |
| N1. Financement très négatif → acheter (squeeze) | Rejetée | +0,29 %/trade mais médiane -2,2 %, 41 % gagnants, 2026 négatif |
| N2. Momentum entre 500+ cryptos (acheter les 10 plus fortes, vendre les 10 plus faibles) | Rejetée | 2023 +69 %, puis 2025 -71 % : -25 %/an, pire baisse -90 % |

## Probabilité de faire x2 en 30 jours, et de tout perdre

Toutes les fenêtres réelles de 30 jours de la période jamais vue (pas de tirage inventé). « Tout perdre » = capital
≤ 10 % (le courtier liquide avant 0). Les liquidations à l'intérieur d'une journée ne sont pas vues : la réalité est un peu pire.

| Stratégie | Levier | x2 en 30 j | Tout perdre | Perdre la moitié | Médiane pour 300 € |
|---|---|---|---|---|---|
| Témoin : acheter BTC et attendre (2023-26) | x5 | 13 % | 2 % | 17 % | 290 € |
| Témoin : acheter BTC et attendre | x10 | 19 % | 18 % | 42 % | 189 € |
| Témoin : acheter BTC et attendre | x20 | 13 % | 69 % | 78 % | 0 € |
| Tendance lente 41 marchés (2022-26) | x10 | 7 % | 0 % | 18 % | 246 € |
| Portage financement grandes cryptos | x10 | 0 % | 0 % | 0 % | 300 € |
| Vendre les nouveaux listings (1/3 du capital par trade) | x3 | 10 % | 0 % | 7 % | 308 € |
| Vendre les nouveaux listings | x5 | 18 % | 1 % | 13 % | 313 € |

Lecture honnête : **aucune piste ne rend le x2 en 1 mois probable**. Le meilleur chiffre (vendre les nouveaux listings
avec levier x5) donne environ 1 chance sur 5-6, avec une petite avance réelle (médiane au-dessus de 300 €), alors que
le levier x10 « au hasard » sur le bitcoin donne autant de x2 mais 1 chance sur 5 de tout perdre et une médiane à 189 €.
Attention : seulement 57 trades sur 2023-26 et le calcul étale chaque trade sur 30 jours (le vrai chemin est plus agité).

## Ce qui est lancé

Robot papier `listings/robot.py` (workflow `listings.yml`, un tour par minute, section « Nouveaux listings Binance »
dans l'appli) : pistes 3a et 3b, 300 € fictifs, aucun ordre. Environ 1 à 2 listings par mois : il faudra plusieurs mois.

## Fichiers

- `code/` : scripts (téléchargement, backtests, Monte Carlo). Les chemins pointent vers `/home/user/labo` (machine de labo).
- `resultats/` : chiffres bruts (JSON/CSV) de chaque piste.
