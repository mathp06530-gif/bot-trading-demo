# Prédire le sens autour des achats et des ventes forcés (22/12/2026)

**Réponse courte : une règle tient, « acheter à l'ouverture d'une crypto sur Coinbase ». Sens juste 69 %, +1,56 % net par trade
sur 87 cas en 2025-2026. Aucun événement n'atteint 80 à 90 % sur la période d'examen. L'IA ne fait pas mieux que les règles simples.**

## Méthode
- 7 357 annonces Binance horodatées, première minute de cotation de 307 cryptos sur Upbit et 481 sur Coinbase,
  prix à la minute des contrats Binance, cryptos disparues comprises, vrai financement compté.
- Choix du sens, du retard et de la durée sur 2020-2024, figé dans `regles.json`, puis un passage sur 2025 à 11/2026.
- Frais et glissement : 0,30 % aller-retour. Les cryptos d'une même annonce comptent pour un seul cas.

## Examen 2025 à novembre 2026 (« sens juste » = avant frais)
| Événement et pari | Cas | Sens juste, choix | Sens juste, examen | Net par trade | Fourchette 95 % |
|---|---|---|---|---|---|
| Ouverture Coinbase : achat à +1 min, tenu 15 min | 87 | 58 % | **69 %** | **+1,56 %** | +0,75 à +2,49 |
| Ouverture Upbit : vente à +5 min, tenue 4 h | 113 | 82 % | 65 % | -0,02 % | -2,57 à +2,24 |
| Ouverture Upbit : vente à +5 min, tenue 24 h | 113 | 84 % | 68 % | +0,91 % | -4,15 à +5,56 |
| Retrait de Binance annoncé : vente, 4 h | 17 | 75 % (8 cas) | 76 % | +2,75 % | -2,45 à +7,05 |
| Retrait de Binance annoncé : vente, 24 h | 17 | 62 % (8 cas) | 71 % | -2,04 % | -22,9 à +12,1 |
| Mise sous surveillance Binance : vente, 4 h | 22 | 80 % (5 cas) | 50 % | +0,95 % | -2,43 à +4,36 |
| Mise sous surveillance Binance : vente, 24 h | 22 | 80 % (5 cas) | 64 % | +3,31 % | +0,06 à +6,52 |
| Ajout au comptant Binance : achat à +2 min, 1 h | 57 | 71 % (7 cas) | 51 % | +2,62 % | -1,29 à +7,42 |
| Retrait du contrat Binance : achat à +15 min, 1 h | 15 | 100 % (8 cas) | 33 % | +12,2 % (un seul gros coup) | -12,1 à +55,4 |

Témoins : mêmes cryptos à des dates au hasard, baisse sur 4 h 52 %, sur 24 h 54-55 %. Ouvertures Coinbase, même heure la veille : 50 %.
Le témoin « veille » affiché dans `examen.txt` ne vaut rien pour les tenues de 24 h : il contient l'événement lui-même.

## Coinbase, ce qui rassure et ce qui inquiète
- Positif sur les 8 trimestres de l'examen. Encore +1,10 % brut sans les 5 meilleurs trades. +1,36 % net avec 0,50 % de frais.
- L'avance disparaît vite : entrée à +5 min, +1,34 % brut ; à +15 min, le sens tombe à 48 %.
- 2020-2024 est bien plus faible : +0,28 % net [-0,29 ; +0,92], presque nul sans les 5 meilleurs trades.
- La période n'est pas vierge : la piste était déjà connue par nos labos x25 et x40, qui avaient vu 2024-2026.
- Les occasions se raréfient : 20 cas au 1er semestre 2026, 3 depuis juillet.
- Le glissement réel de la première minute n'est pas mesuré. Seul un essai en direct fictif peut le dire.

## Upbit
Le sens est bien prévisible (68 % contre 55 % au hasard), mais quelques envolées énormes mangent le gain (pire trade -140 %).
Avec un stop à 20 %, tenue 24 h : 64 % de gagnants, +2,99 % net [+0,06 ; +5,84]. Ce stop a été regardé APRÈS l'examen :
c'est une piste, pas une preuve. La liste ne contient que les cryptos encore cotées sur Upbit.

## Déblocages de jetons (9 cryptos à calendrier mensuel)
Vente 3 jours avant la date : 63 % de baisses contre 58 % les autres jours, 191 cas. Avance trop petite. Après la date : rien.
Dates tirées des calendriers mensuels connus, vérifiées par la presse pour ARB, ZRO, SEI, SUI et APT seulement (APT à un jour près).

## Liquidations en cascade (336 cryptos, top 50 de chaque mois)
Choc de 15 min avec volume énorme, pari contre le choc, frais 0,20 %. Les vraies liquidations ne sont pas publiées
gratuitement : le choc de prix et de volume les remplace.
Chutes extrêmes, 1 h : 84 % de rebonds avant 2024 (62 cas, 23 jours), **48 % depuis 2024** (73 cas, 27 jours). Ne tient pas.

## IA contre règle simple
- Tous événements, 2025-2026, 421 cas : 1 h, 59 % contre 58 % ; 4 h, 62 % contre 58 % (étiquettes mélangées : 60 %) ; 24 h, 62 % contre 63 %.
  Les fourchettes de gain contiennent toutes zéro.
- Coinbase : l'IA fait 64 %, la règle simple 69 %.
- Cascades : seule la tenue de 24 h ressort (10 % les plus sûrs : 64 % contre 60 %, +2,06 % par jour, t 2,2, 101 jours).
  C'est 1 case sur 12 regardées, donc non prouvé.

## Refaire
Lancer les scripts `1_` à `14_` dans l'ordre. `labo_union/donnees.py` doit avoir rempli son cache avant.
