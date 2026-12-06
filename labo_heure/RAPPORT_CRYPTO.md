# Labo crypto « très court » avec les frais MoonX / BYDFi

Frais : au marché 13.0 pb aller-retour, en ordres limite 4.0 pb (1 pb = 0,01 %). « brut » = avant frais. p hasard < 0,05 = pas le hasard.

| Piste | Marché | Trades | Brut pb | t | NET marché | NET limite | avant 2023 | 2023-24 | 2025-26 | p hasard | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1. Fin de journée : dernière 1/2 h suit la journée | BTCUSDT | 2526 | 4.03 | 4.81 | -8.97 | **0.03** | 8.22 (1096) | 1.18 (731) | 0.42 (699) | 0.0 | réel avant frais, mangé par les frais |
| 1a. Idem, journée > 3 % | BTCUSDT | 553 | 6.17 | 2.26 | -6.83 | **2.17** | 10.87 (315) | 0.83 (139) | -1.32 (99) | 0.002 | réel avant frais, mangé par les frais |
| 1b. Dernière 1/2 h suit la 1re 1/2 h | BTCUSDT | 2526 | -0.81 | -0.96 | -13.81 | **-4.81** | -1.21 (1096) | 0.35 (731) | -1.39 (699) | 0.794 | non |
| 2. Excès 5 min > 4 écarts-types : retour 1 h | BTCUSDT | 3613 | -3.87 | -2.07 | -16.87 | **-7.87** | -3.56 (1540) | -2.18 (1082) | -6.19 (991) | 0.999 | non |
| 2b. Excès 5 min : on SUIT 1 h (contrôle) | BTCUSDT | 3613 | 3.87 | 2.07 | -9.13 | **-0.13** | 3.56 (1540) | 2.18 (1082) | 6.19 (991) | 0.0 | PISTE (récente) |
| 2c. Excès 5 min > 6 écarts-types : retour 1 h | BTCUSDT | 1249 | -7.3 | -2.0 | -20.3 | **-11.3** | -13.11 (566) | 1.33 (378) | -7.23 (305) | 1.0 | non |
| 3. Heure avant le financement, contre le côté qui paie | BTCUSDT | 3640 | 1.49 | 1.18 | -11.51 | **-2.51** | 2.55 (1563) | 2.56 (889) | -0.72 (1188) | 0.123 | non |
| 3b. Capture du financement extrême (côté qui reçoit, 1 h) | BTCUSDT | 441 | 9.12 | 2.37 | -3.88 | **5.12** | 12.62 (180) | 6.77 (171) | 6.62 (90) | 0.004 | SOLIDE en ordres limite |
| 3c. Capture financement, seuil 1,5 é.-t. (robustesse) | BTCUSDT | 861 | 5.77 | 2.32 | -7.23 | **1.77** | 8.84 (292) | 6.95 (266) | 1.77 (303) | 0.004 | réel avant frais, mangé par les frais |
| 3d. Capture financement, seuil 3 é.-t. (robustesse) | BTCUSDT | 161 | 18.81 | 2.21 | 5.81 | **14.81** | 29.89 (81) | 2.21 (65) | 30.93 (15) | 0.001 | réel avant frais, mangé par les frais |
| 3e. Capture financement, 10 min seulement | BTCUSDT | 441 | 1.51 | 0.96 | -11.49 | **-2.49** | -0.25 (180) | 4.07 (171) | 0.16 (90) | 0.117 | non |
| 3f. Capture financement : part du PRIX seul (sans le financement reçu) | BTCUSDT | 441 | 5.27 | 1.37 | -7.73 | **1.27** | 5.86 (180) | 4.23 (171) | 6.04 (90) | 0.035 | PISTE (récente) |
| 4. 22 h-23 h UTC achat | BTCUSDT | 2526 | 3.05 | 2.51 | -9.95 | **-0.95** | 1.91 (1096) | 6.07 (731) | 1.69 (699) | 0.027 | réel avant frais, mangé par les frais |
| 6. Shen 2022 : 16h30-17h NY suit le début de journée | BTCUSDT | 2525 | 0.68 | 0.74 | -12.32 | **-3.32** | 0.77 (1095) | 0.27 (731) | 0.97 (699) | 0.222 | non |
| 6b. Shen 2022 : 16h30-17h NY contre 16h-16h30 | BTCUSDT | 2524 | 0.42 | 0.45 | -12.58 | **-3.58** | 1.75 (1095) | -1.01 (730) | -0.17 (699) | 0.307 | non |
| 6c. Shen 2022 : les deux signaux | BTCUSDT | 2525 | 0.42 | 0.46 | -12.58 | **-3.58** | 1.41 (1095) | -0.75 (731) | 0.1 (699) | 0.318 | non |
| 7. Flux acheteurs extrême 1 h : on SUIT 1 h | BTCUSDT | 8908 | -0.67 | -1.04 | -13.67 | **-4.67** | -0.7 (3986) | 0.17 (2608) | -1.56 (2314) | 0.822 | non |
| 7b. Flux acheteurs extrême 1 h : RETOUR 1 h | BTCUSDT | 8908 | 0.67 | 1.04 | -12.33 | **-3.33** | 0.7 (3986) | -0.17 (2608) | 1.56 (2314) | 0.157 | non |
| 7c. Flux très extrême (> 3 é.-t.) : on SUIT 1 h | BTCUSDT | 1135 | 0.52 | 0.3 | -12.48 | **-3.48** | -0.8 (520) | 2.67 (343) | 0.32 (272) | 0.396 | non |
| 9. Trou du CME (dimanche soir) : retour 1 h | BTCUSDT | 186 | -8.16 | -1.01 | -21.16 | **-12.16** | 3.51 (94) | -20.26 (47) | -19.88 (45) | 0.963 | non |
| 5. Ouverture Wall Street 1 h (achat, choisi avant 2023) | BTCUSDT | 1804 | -1.43 | -0.61 | -14.43 | **-5.43** | 1.58 (783) | -1.91 (522) | -5.65 (499) | 0.893 | non |
| 10. Heure après l'échéance Deribit vendredi 8 h (achat, choisi avant 2023) | BTCUSDT | 361 | 8.12 | 1.63 | -4.88 | **4.12** | 10.05 (157) | 4.7 (104) | 8.65 (100) | 0.017 | PISTE (récente) |
| 1. Fin de journée : dernière 1/2 h suit la journée | ETHUSDT | 2526 | 2.65 | 2.46 | -10.35 | **-1.35** | 8.42 (1096) | -0.4 (731) | -3.2 (699) | 0.013 | réel avant frais, mangé par les frais |
| 1a. Idem, journée > 3 % | ETHUSDT | 847 | 6.78 | 2.74 | -6.22 | **2.78** | 13.84 (477) | 1.48 (166) | -5.45 (204) | 0.001 | réel avant frais, mangé par les frais |
| 1b. Dernière 1/2 h suit la 1re 1/2 h | ETHUSDT | 2526 | 1.06 | 0.98 | -11.94 | **-2.94** | 2.29 (1096) | -0.32 (731) | 0.57 (699) | 0.201 | non |
| 2. Excès 5 min > 4 écarts-types : retour 1 h | ETHUSDT | 3606 | -2.64 | -1.06 | -15.64 | **-6.64** | -1.89 (1448) | 0.6 (1073) | -6.83 (1085) | 0.975 | non |
| 2b. Excès 5 min : on SUIT 1 h (contrôle) | ETHUSDT | 3606 | 2.64 | 1.06 | -10.36 | **-1.36** | 1.89 (1448) | -0.6 (1073) | 6.83 (1085) | 0.027 | PISTE (récente) |
| 2c. Excès 5 min > 6 écarts-types : retour 1 h | ETHUSDT | 1217 | -5.04 | -1.12 | -18.04 | **-9.04** | 0.26 (460) | -3.33 (381) | -13.26 (376) | 0.982 | non |
| 3. Heure avant le financement, contre le côté qui paie | ETHUSDT | 3677 | -0.1 | -0.06 | -13.1 | **-4.1** | 0.77 (1567) | -1.37 (853) | -0.31 (1257) | 0.629 | non |
| 3b. Capture du financement extrême (côté qui reçoit, 1 h) | ETHUSDT | 399 | 1.17 | 0.21 | -11.83 | **-2.83** | -1.89 (177) | 6.87 (144) | -2.4 (78) | 0.38 | non |
| 3c. Capture financement, seuil 1,5 é.-t. (robustesse) | ETHUSDT | 780 | -3.87 | -1.04 | -16.87 | **-7.87** | -4.64 (293) | 5.62 (230) | -11.5 (257) | 0.899 | non |
| 3d. Capture financement, seuil 3 é.-t. (robustesse) | ETHUSDT | 180 | -3.31 | -0.38 | -16.31 | **-7.31** | -7.16 (90) | -6.96 (65) | 20.07 (25) | 0.697 | non |
| 3e. Capture financement, 10 min seulement | ETHUSDT | 399 | -6.46 | -2.56 | -19.46 | **-10.46** | -13.72 (177) | 1.29 (144) | -4.28 (78) | 0.999 | non |
| 3f. Capture financement : part du PRIX seul (sans le financement reçu) | ETHUSDT | 399 | -4.0 | -0.72 | -17.0 | **-8.0** | -10.8 (177) | 4.01 (144) | -3.36 (78) | 0.838 | non |
| 4. 22 h-23 h UTC achat | ETHUSDT | 2526 | 3.8 | 2.35 | -9.2 | **-0.2** | 2.94 (1096) | 6.73 (731) | 2.08 (699) | 0.038 | réel avant frais, mangé par les frais |
| 6. Shen 2022 : 16h30-17h NY suit le début de journée | ETHUSDT | 2524 | 1.96 | 1.61 | -11.04 | **-2.04** | 3.21 (1094) | 0.03 (731) | 2.04 (699) | 0.051 | non |
| 6b. Shen 2022 : 16h30-17h NY contre 16h-16h30 | ETHUSDT | 2520 | 1.47 | 1.2 | -11.53 | **-2.53** | 3.57 (1093) | 0.45 (728) | -0.77 (699) | 0.099 | non |
| 6c. Shen 2022 : les deux signaux | ETHUSDT | 2525 | 0.44 | 0.36 | -12.56 | **-3.56** | 2.45 (1095) | -1.06 (731) | -1.13 (699) | 0.355 | non |
| 7. Flux acheteurs extrême 1 h : on SUIT 1 h | ETHUSDT | 8939 | 0.93 | 1.2 | -12.07 | **-3.07** | 1.78 (3896) | 0.96 (2673) | -0.5 (2370) | 0.151 | non |
| 7b. Flux acheteurs extrême 1 h : RETOUR 1 h | ETHUSDT | 8939 | -0.93 | -1.2 | -13.93 | **-4.93** | -1.78 (3896) | -0.96 (2673) | 0.5 (2370) | 0.844 | non |
| 7c. Flux très extrême (> 3 é.-t.) : on SUIT 1 h | ETHUSDT | 1127 | 2.09 | 0.97 | -10.91 | **-1.91** | 3.05 (484) | 3.85 (357) | -1.72 (286) | 0.184 | non |
| 8. Le BTC mène : la crypto suit un gros mouvement du BTC, 1 h | ETHUSDT | 1688 | 5.32 | 1.77 | -7.68 | **1.32** | 4.34 (781) | 6.07 (454) | 6.26 (453) | 0.009 | SOLIDE en ordres limite |
| 8b. Le BTC mène : version 15 min | ETHUSDT | 1897 | 3.13 | 1.7 | -9.87 | **-0.87** | -0.1 (862) | 7.56 (520) | 4.05 (515) | 0.001 | PISTE (récente) |
| 9. Trou du CME (dimanche soir) : retour 1 h | ETHUSDT | 236 | 0.5 | 0.06 | -12.5 | **-3.5** | 19.64 (118) | -34.24 (49) | -7.57 (69) | 0.442 | non |
| 5. Ouverture Wall Street 1 h (achat, choisi avant 2023) | ETHUSDT | 1804 | -3.44 | -1.16 | -16.44 | **-7.44** | 3.58 (783) | -5.46 (522) | -12.33 (499) | 0.977 | non |
| 10. Heure après l'échéance Deribit vendredi 8 h (achat, choisi avant 2023) | ETHUSDT | 361 | 8.09 | 1.69 | -4.91 | **4.09** | 7.76 (157) | 6.24 (104) | 10.54 (100) | 0.046 | PISTE (récente) |
| 1. Fin de journée : dernière 1/2 h suit la journée | SOLUSDT | 2261 | 2.25 | 1.42 | -10.75 | **-1.75** | 6.4 (833) | 0.11 (730) | -0.46 (698) | 0.117 | non |
| 1a. Idem, journée > 3 % | SOLUSDT | 1069 | 3.97 | 1.38 | -9.03 | **-0.03** | 8.29 (495) | 1.89 (329) | -1.96 (245) | 0.071 | non |
| 1b. Dernière 1/2 h suit la 1re 1/2 h | SOLUSDT | 2250 | 1.03 | 0.65 | -11.97 | **-2.97** | -0.51 (830) | 2.63 (727) | 1.2 (693) | 0.276 | non |
| 2. Excès 5 min > 4 écarts-types : retour 1 h | SOLUSDT | 2676 | -2.16 | -0.6 | -15.16 | **-6.16** | -3.17 (1002) | 5.26 (837) | -8.37 (837) | 0.81 | non |
| 2b. Excès 5 min : on SUIT 1 h (contrôle) | SOLUSDT | 2676 | 2.16 | 0.6 | -10.84 | **-1.84** | 3.17 (1002) | -5.26 (837) | 8.37 (837) | 0.184 | non |
| 2c. Excès 5 min > 6 écarts-types : retour 1 h | SOLUSDT | 764 | 11.08 | 1.25 | -1.92 | **7.08** | 17.55 (268) | 23.35 (241) | -7.33 (255) | 0.009 | réel avant frais, mangé par les frais |
| 3. Heure avant le financement, contre le côté qui paie | SOLUSDT | 3622 | 0.05 | 0.02 | -12.95 | **-3.95** | -1.09 (1209) | 3.39 (1021) | -1.4 (1392) | 0.619 | non |
| 3b. Capture du financement extrême (côté qui reçoit, 1 h) | SOLUSDT | 360 | 9.95 | 0.77 | -3.05 | **5.95** | 32.03 (130) | 5.8 (158) | -20.81 (72) | 0.062 | non |
| 3c. Capture financement, seuil 1,5 é.-t. (robustesse) | SOLUSDT | 565 | 13.84 | 1.54 | 0.84 | **9.84** | 26.73 (191) | 13.06 (246) | -3.91 (128) | 0.004 | réel avant frais, mangé par les frais |
| 3d. Capture financement, seuil 3 é.-t. (robustesse) | SOLUSDT | 146 | 30.35 | 1.03 | 17.35 | **26.35** | 52.34 (69) | 17.94 (50) | -2.85 (27) | 0.002 | SOLIDE même au marché |
| 3e. Capture financement, 10 min seulement | SOLUSDT | 360 | -5.09 | -0.85 | -18.09 | **-9.09** | -4.49 (130) | -5.69 (158) | -4.84 (72) | 0.965 | non |
| 3f. Capture financement : part du PRIX seul (sans le financement reçu) | SOLUSDT | 360 | -2.98 | -0.23 | -15.98 | **-6.98** | 3.57 (130) | 1.42 (158) | -24.45 (72) | 0.678 | non |
| 4. 22 h-23 h UTC achat | SOLUSDT | 2264 | 2.62 | 1.05 | -10.38 | **-1.38** | -2.94 (834) | 10.42 (731) | 1.08 (699) | 0.322 | non |
| 6. Shen 2022 : 16h30-17h NY suit le début de journée | SOLUSDT | 2258 | 2.04 | 1.15 | -10.96 | **-1.96** | 5.3 (830) | -0.27 (731) | 0.58 (697) | 0.151 | non |
| 6b. Shen 2022 : 16h30-17h NY contre 16h-16h30 | SOLUSDT | 2247 | 0.58 | 0.32 | -12.42 | **-3.42** | 4.43 (827) | -1.1 (728) | -2.26 (692) | 0.387 | non |
| 6c. Shen 2022 : les deux signaux | SOLUSDT | 2261 | 1.31 | 0.74 | -11.69 | **-2.69** | 4.66 (831) | -0.61 (731) | -0.66 (699) | 0.236 | non |
| 7. Flux acheteurs extrême 1 h : on SUIT 1 h | SOLUSDT | 7460 | -1.32 | -1.15 | -14.32 | **-5.32** | 0.41 (2578) | -3.84 (2530) | -0.51 (2352) | 0.794 | non |
| 7b. Flux acheteurs extrême 1 h : RETOUR 1 h | SOLUSDT | 7460 | 1.32 | 1.15 | -11.68 | **-2.68** | -0.41 (2578) | 3.84 (2530) | 0.51 (2352) | 0.187 | non |
| 7c. Flux très extrême (> 3 é.-t.) : on SUIT 1 h | SOLUSDT | 1073 | -2.67 | -0.84 | -15.67 | **-6.67** | -2.67 (436) | 2.34 (377) | -9.92 (260) | 0.751 | non |
| 8. Le BTC mène : la crypto suit un gros mouvement du BTC, 1 h | SOLUSDT | 2757 | -6.96 | -2.18 | -19.96 | **-10.96** | -10.08 (1202) | -9.67 (974) | 4.07 (581) | 0.997 | non |
| 8b. Le BTC mène : version 15 min | SOLUSDT | 3204 | -1.41 | -0.65 | -14.41 | **-5.41** | -2.5 (1377) | 0.41 (1158) | -2.33 (669) | 0.901 | non |
| 9. Trou du CME (dimanche soir) : retour 1 h | SOLUSDT | 263 | -21.59 | -2.33 | -34.59 | **-25.59** | -20.61 (96) | -29.92 (87) | -13.7 (80) | 0.998 | non |
| 5. Ouverture Wall Street 1 h (achat, choisi avant 2023) | SOLUSDT | 1619 | -2.54 | -0.6 | -15.54 | **-6.54** | 8.05 (598) | -5.62 (522) | -12.0 (499) | 0.893 | non |
| 10. Heure après l'échéance Deribit vendredi 8 h (vente, choisi avant 2023) | SOLUSDT | 323 | -4.79 | -0.68 | -17.79 | **-8.79** | 0.53 (119) | -1.26 (104) | -14.79 (100) | 0.68 | non |
| 1. Fin de journée : dernière 1/2 h suit la journée | XRPUSDT | 2505 | 5.59 | 4.25 | -7.41 | **1.59** | 12.14 (1079) | 2.29 (729) | -1.09 (697) | 0.0 | réel avant frais, mangé par les frais |
| 1a. Idem, journée > 3 % | XRPUSDT | 822 | 11.61 | 3.35 | -1.39 | **7.61** | 22.93 (449) | 4.46 (180) | -8.07 (193) | 0.0 | réel avant frais, mangé par les frais |
| 1b. Dernière 1/2 h suit la 1re 1/2 h | XRPUSDT | 2485 | 0.51 | 0.38 | -12.49 | **-3.49** | 2.61 (1068) | -0.6 (722) | -1.55 (695) | 0.372 | non |
| 2. Excès 5 min > 4 écarts-types : retour 1 h | XRPUSDT | 3241 | -4.17 | -1.22 | -17.17 | **-8.17** | -7.1 (1401) | 1.74 (997) | -6.27 (843) | 0.987 | non |
| 2b. Excès 5 min : on SUIT 1 h (contrôle) | XRPUSDT | 3241 | 4.17 | 1.22 | -8.83 | **0.17** | 7.1 (1401) | -1.74 (997) | 6.27 (843) | 0.019 | PISTE (récente) |
| 2c. Excès 5 min > 6 écarts-types : retour 1 h | XRPUSDT | 1134 | 8.51 | 1.12 | -4.49 | **4.51** | 21.06 (502) | 3.93 (378) | -9.46 (254) | 0.005 | réel avant frais, mangé par les frais |
| 3. Heure avant le financement, contre le côté qui paie | XRPUSDT | 3578 | -2.82 | -1.45 | -15.82 | **-6.82** | -7.06 (1562) | -1.23 (767) | 1.51 (1249) | 0.957 | non |
| 3b. Capture du financement extrême (côté qui reçoit, 1 h) | XRPUSDT | 472 | -3.92 | -0.52 | -16.92 | **-7.92** | -3.26 (209) | -3.07 (158) | -6.5 (105) | 0.795 | non |
| 3c. Capture financement, seuil 1,5 é.-t. (robustesse) | XRPUSDT | 823 | -8.29 | -1.51 | -21.29 | **-12.29** | -7.21 (314) | -5.66 (257) | -12.32 (252) | 0.992 | non |
| 3d. Capture financement, seuil 3 é.-t. (robustesse) | XRPUSDT | 185 | -7.33 | -0.56 | -20.33 | **-11.33** | -9.7 (92) | -6.68 (71) | 0.51 (22) | 0.831 | non |
| 3e. Capture financement, 10 min seulement | XRPUSDT | 472 | -8.26 | -2.38 | -21.26 | **-12.26** | -13.85 (209) | -8.41 (158) | 3.1 (105) | 1.0 | non |
| 3f. Capture financement : part du PRIX seul (sans le financement reçu) | XRPUSDT | 472 | -9.96 | -1.31 | -22.96 | **-13.96** | -13.37 (209) | -6.69 (158) | -8.08 (105) | 0.978 | non |
| 4. 22 h-23 h UTC achat | XRPUSDT | 2516 | 1.42 | 0.7 | -11.58 | **-2.58** | 2.24 (1086) | 1.15 (731) | 0.41 (699) | 0.389 | non |
| 6. Shen 2022 : 16h30-17h NY suit le début de journée | XRPUSDT | 2502 | 0.85 | 0.56 | -12.15 | **-3.15** | -0.48 (1079) | 3.73 (725) | -0.09 (698) | 0.277 | non |
| 6b. Shen 2022 : 16h30-17h NY contre 16h-16h30 | XRPUSDT | 2467 | 0.85 | 0.55 | -12.15 | **-3.15** | 0.26 (1059) | 1.61 (714) | 0.98 (694) | 0.289 | non |
| 6c. Shen 2022 : les deux signaux | XRPUSDT | 2513 | 2.12 | 1.4 | -10.88 | **-1.88** | 2.08 (1083) | 1.8 (731) | 2.51 (699) | 0.078 | non |
| 7. Flux acheteurs extrême 1 h : on SUIT 1 h | XRPUSDT | 8617 | -0.8 | -0.69 | -13.8 | **-4.8** | -0.29 (3652) | -1.88 (2559) | -0.43 (2406) | 0.725 | non |
| 7b. Flux acheteurs extrême 1 h : RETOUR 1 h | XRPUSDT | 8617 | 0.8 | 0.69 | -12.2 | **-3.2** | 0.29 (3652) | 1.88 (2559) | 0.43 (2406) | 0.263 | non |
| 7c. Flux très extrême (> 3 é.-t.) : on SUIT 1 h | XRPUSDT | 1322 | 2.74 | 0.8 | -10.26 | **-1.26** | 3.02 (555) | 0.52 (456) | 5.51 (311) | 0.19 | non |
| 8. Le BTC mène : la crypto suit un gros mouvement du BTC, 1 h | XRPUSDT | 3177 | 3.06 | 1.17 | -9.94 | **-0.94** | 2.46 (1297) | 0.17 (1197) | 9.26 (683) | 0.073 | non |
| 8b. Le BTC mène : version 15 min | XRPUSDT | 3766 | 5.25 | 2.92 | -7.75 | **1.25** | 5.54 (1504) | 4.0 (1466) | 7.0 (796) | 0.0 | PISTE (récente) |
| 9. Trou du CME (dimanche soir) : retour 1 h | XRPUSDT | 250 | 9.05 | 1.17 | -3.95 | **5.05** | 26.33 (120) | -4.16 (67) | -9.81 (63) | 0.07 | non |
| 5. Ouverture Wall Street 1 h (vente, choisi avant 2023) | XRPUSDT | 1799 | 5.38 | 1.69 | -7.62 | **1.38** | 8.69 (778) | 4.26 (522) | 1.41 (499) | 0.007 | réel avant frais, mangé par les frais |
| 10. Heure après l'échéance Deribit vendredi 8 h (vente, choisi avant 2023) | XRPUSDT | 359 | -4.73 | -0.79 | -17.73 | **-8.73** | 10.77 (155) | -12.68 (104) | -20.49 (100) | 0.748 | non |
| 1. Fin de journée : dernière 1/2 h suit la journée | DOGEUSDT | 2330 | 4.36 | 1.94 | -8.64 | **0.36** | 13.37 (903) | 0.33 (729) | -3.1 (698) | 0.018 | réel avant frais, mangé par les frais |
| 1a. Idem, journée > 3 % | DOGEUSDT | 929 | 7.03 | 1.33 | -5.97 | **3.03** | 20.55 (403) | -1.17 (271) | -5.6 (255) | 0.018 | réel avant frais, mangé par les frais |
| 1b. Dernière 1/2 h suit la 1re 1/2 h | DOGEUSDT | 2317 | -2.53 | -1.12 | -15.53 | **-6.53** | -8.05 (903) | 1.95 (722) | 0.0 (692) | 0.895 | non |
| 2. Excès 5 min > 4 écarts-types : retour 1 h | DOGEUSDT | 3103 | 10.81 | 2.6 | -2.19 | **6.81** | 25.95 (1261) | 5.94 (945) | -5.35 (897) | 0.0 | réel avant frais, mangé par les frais |
| 2b. Excès 5 min : on SUIT 1 h (contrôle) | DOGEUSDT | 3103 | -10.81 | -2.6 | -23.81 | **-14.81** | -25.95 (1261) | -5.94 (945) | 5.35 (897) | 1.0 | non |
| 2c. Excès 5 min > 6 écarts-types : retour 1 h | DOGEUSDT | 1120 | 13.65 | 1.65 | 0.65 | **9.65** | 25.91 (490) | 18.52 (339) | -12.66 (291) | 0.001 | réel avant frais, mangé par les frais |
| 3. Heure avant le financement, contre le côté qui paie | DOGEUSDT | 3057 | -4.29 | -1.62 | -17.29 | **-8.29** | -10.26 (1176) | -2.81 (765) | 0.99 (1116) | 0.984 | non |
| 3b. Capture du financement extrême (côté qui reçoit, 1 h) | DOGEUSDT | 396 | -1.9 | -0.15 | -14.9 | **-5.9** | 24.97 (126) | -25.88 (192) | 13.72 (78) | 0.597 | non |
| 3c. Capture financement, seuil 1,5 é.-t. (robustesse) | DOGEUSDT | 708 | -7.74 | -0.91 | -20.74 | **-11.74** | 1.15 (230) | -22.97 (278) | 3.23 (200) | 0.946 | non |
| 3d. Capture financement, seuil 3 é.-t. (robustesse) | DOGEUSDT | 154 | 4.17 | 0.15 | -8.83 | **0.17** | 59.93 (58) | -33.84 (81) | -6.15 (15) | 0.329 | non |
| 3e. Capture financement, 10 min seulement | DOGEUSDT | 396 | -1.99 | -0.28 | -14.99 | **-5.99** | -15.0 (126) | 6.49 (192) | -1.87 (78) | 0.769 | non |
| 3f. Capture financement : part du PRIX seul (sans le financement reçu) | DOGEUSDT | 396 | -7.87 | -0.61 | -20.87 | **-11.87** | 12.16 (126) | -29.36 (192) | 12.68 (78) | 0.868 | non |
| 4. 22 h-23 h UTC achat | DOGEUSDT | 2335 | 6.74 | 2.57 | -6.26 | **2.74** | 6.11 (905) | 11.14 (731) | 2.94 (699) | 0.045 | réel avant frais, mangé par les frais |
| 6. Shen 2022 : 16h30-17h NY suit le début de journée | DOGEUSDT | 2331 | 3.19 | 1.82 | -9.81 | **-0.81** | 2.02 (904) | 2.61 (731) | 5.32 (696) | 0.059 | non |
| 6b. Shen 2022 : 16h30-17h NY contre 16h-16h30 | DOGEUSDT | 2298 | 7.05 | 3.96 | -5.95 | **3.05** | 13.3 (891) | 6.64 (717) | -0.6 (690) | 0.001 | réel avant frais, mangé par les frais |
| 6c. Shen 2022 : les deux signaux | DOGEUSDT | 2334 | 4.35 | 2.48 | -8.65 | **0.35** | 6.03 (904) | 7.55 (731) | -1.16 (699) | 0.01 | réel avant frais, mangé par les frais |
| 7. Flux acheteurs extrême 1 h : on SUIT 1 h | DOGEUSDT | 7998 | -1.6 | -1.35 | -14.6 | **-5.6** | -4.02 (3133) | -1.24 (2548) | 1.28 (2317) | 0.843 | non |
| 7b. Flux acheteurs extrême 1 h : RETOUR 1 h | DOGEUSDT | 7998 | 1.6 | 1.35 | -11.4 | **-2.4** | 4.02 (3133) | 1.24 (2548) | -1.28 (2317) | 0.169 | non |
| 7c. Flux très extrême (> 3 é.-t.) : on SUIT 1 h | DOGEUSDT | 1299 | 1.2 | 0.31 | -11.8 | **-2.8** | 3.03 (538) | -2.49 (443) | 3.25 (318) | 0.372 | non |
| 8. Le BTC mène : la crypto suit un gros mouvement du BTC, 1 h | DOGEUSDT | 2881 | 0.79 | 0.19 | -12.21 | **-3.21** | -6.01 (1247) | 3.43 (1004) | 10.02 (630) | 0.435 | non |
| 8b. Le BTC mène : version 15 min | DOGEUSDT | 3389 | 2.42 | 1.08 | -10.58 | **-1.58** | 3.79 (1444) | 0.35 (1212) | 3.16 (733) | 0.027 | réel avant frais, mangé par les frais |
| 9. Trou du CME (dimanche soir) : retour 1 h | DOGEUSDT | 249 | 12.9 | 1.27 | -0.1 | **8.9** | 34.05 (98) | 4.98 (72) | -6.11 (79) | 0.07 | non |
| 5. Ouverture Wall Street 1 h (vente, choisi avant 2023) | DOGEUSDT | 1667 | 6.13 | 1.12 | -6.87 | **2.13** | 1.2 (646) | 10.4 (522) | 8.04 (499) | 0.012 | PISTE (récente) |
| 10. Heure après l'échéance Deribit vendredi 8 h (achat, choisi avant 2023) | DOGEUSDT | 333 | 6.07 | 0.72 | -6.93 | **2.07** | 3.78 (129) | -0.1 (104) | 15.43 (100) | 0.264 | non |

Colonnes des périodes = brut pb (nombre de trades).
Données : BTCUSDT 2020-01-01→2026-11-30, DOGEUSDT 2020-07-10→2026-11-30, ETHUSDT 2020-01-01→2026-11-30, SOLUSDT 2020-09-14→2026-11-30, XRPUSDT 2020-01-06→2026-11-30
