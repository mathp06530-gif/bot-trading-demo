# Armée de bots (compte DÉMO Capital.com)

Repartie de zéro le 02/12/2026. L'ancien code (bot, IA, Élan crypto…) est entier dans les branches
`sauvegarde-02-12` et `sauvegarde-26-11`.

- **Page de suivi** : https://mathp06530-gif.github.io/bot-trading-demo/docs/
- **Les soldats** (`armee/agents.py`) : Tendance, Cassure, Rebond, Élan, Supertrend. Chacun lit les graphiques
  15 min et 1 h de 12 marchés (or, argent, pétrole, gaz, US100, US500, US30, DE40, EUR/USD, GBP/USD, BTC, ETH).
- **L'entraînement** (`armee/entrainement.py`, chaque dimanche 19 h) : chaque soldat x marché x graphique est
  testé sur l'historique Capital.com. Choisi sur 70 % de l'historique, contrôlé sur les 30 % les plus récents.
  Seules les recrues gagnantes sur les deux, après spread, vont au combat.
- **Le général** (`armee/general.py`, chaque minute) : à chaque bougie fermée, il classe les signaux des recrues
  et prend les meilleurs. Règles : 5 € perdus au maximum par trade, stop à 1,5 ATR (élargi si Capital.com
  impose plus pour le stop garanti), objectif à 1 à 3 fois le stop, levier x10 (ou le maximum autorisé),
  5 positions max, une par marché.
- **Réglages** : `armee/reglages.py`.
- **Soldat memecoins** (`memecoins/soldat.py`, toutes les 2 min) : trading FICTIF de memecoins Solana sur les prix publics GeckoTerminal. Aucun argent réel.
- **Tout arrêter** : onglet Actions > « Armée - en direct » > « ... » > Disable workflow.
