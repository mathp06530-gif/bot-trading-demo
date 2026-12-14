# Labo vidéos : le bot apprend des vidéos de trading

Tout tourne seul sur GitHub : ni PC, ni quota Claude. Aucun ordre, rien acheté.

1. `videos.json` : la liste des vidéos à regarder (213 vidéos de TRADING RUSH, ~28 h).
2. `regarder.py` : **Gemini** (clé gratuite, secret `GEMINI_API_KEY`) regarde chaque vidéo (image + son) et écrit
   `fiches/<id>.json` : résumé, résultats annoncés, stratégies en règles codables, et un maximum de notes
   (règles exactes avec l'instant, réglages, gestion du risque, erreurs à éviter, filtres, trades montrés, idées).
   Ordre : scalping/crypto/levier d'abord, puis stratégies testées, puis le reste. Quota gratuit ~8 h de vidéo/jour.
3. `tester.py` : chaque stratégie est testée avec **ses** règles et **son** unité de temps (1 min à 1 jour) sur
   BTC, ETH, SOL, BNB, XRP (bougies Binance), frais MoonX 0,10 % aller-retour, entrée à la bougie suivante,
   stop compté en premier, témoin « prix mélangés », développement jusqu'à fin 2022, examen 2023-2026 jamais vu.
4. `mere.py` : la stratégie mère fait voter les règles qui tiennent en développement (moins de trades, plus précis),
   choisie sur le développement seulement, puis un seul passage à l'examen.
5. `lancer.py` écrit `RESULTATS.md` (tableau + stratégie mère) et `NOTES.md` (toutes les notes par thème).

Workflow : `.github/workflows/videos.yml`, chaque nuit à 2 h 05 (Paris). Pour arrêter : Actions > Labo vidéos > Disable.
Limite connue : les règles « première bougie de la séance », figures de chandeliers ou jugement visuel ne se
traduisent pas encore toutes ; Gemini le note dans le champ `manque` de chaque fiche.
