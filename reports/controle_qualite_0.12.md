# Rapport de contrôle qualité — PC 0.12.0

## Recette sur les exports opérateur

Capture réelle distincte de la capture d'écran précédente (état initial 1). Les fichiers hil_d1.csv et hil_d1.json présentent 240 horodatages et états identiques, temps relatifs concordants, firmware 0.9.0-d1-input, 240/240 dialogues, erreur nulle, 10 transitions stables, état OBSERVATION. Les données brutes ne sont pas reproduites dans le dépôt.

| Mesure | Résultat |
|---|---:|
| Durée | 19,917 s |
| Intervalle entre échantillons | 79 à 86 ms |
| Cadence moyenne | 11,9998 échantillons/s |
| Temps aller-retour série moyen | 29,219 ms |
| Cycles complets front montant à front montant | 4 |
| Période moyenne estimée | 4,003 s |
| Encadrement conditionnel de la période moyenne | 3,98225 à 4,02375 s |
| Fréquence estimée | 0,24981264 Hz |
| Rapport cyclique estimé | 49,9594 % |
| Durée haute moyenne (intervalles complets) | 1,999875 s |
| Durée basse moyenne (intervalles complets) | 2,0003 s |

## Vérification logicielle

84/84 tests Python Qt offscreen réussis ; un avertissement de dépréciation pytest d'une dépendance. Tests de signal synthétique, signal constant, données incomplètes ou invalides, intégration graphique et JSON ; exécution du calcul sur les exports réels effectuée hors matériel. Firmware inchangé ; aucun code étudiant ajouté ni aucune commande de sortie. Nouveau rendu macOS à vérifier.

## Limites

La période est estimée au milieu des intervalles de transition, sous hypothèse de fronts non manqués. L'intervalle annoncé ne couvre ni erreurs d'horloge ni transitions non échantillonnées. La cadence de 12 échantillons/s ne permet pas de mesurer un PWM rapide. Pas de certification métrologique ni qualification électrique générale. Le test fonctionnel porte uniquement sur une entrée lente. Contrôle de développement distinct.

## Confirmation macOS

Capture opérateur du 1er janvier : version PC 0.12.0, acquisition 240/240, 10 transitions stables, 4 cycles, période 3,995 s, fréquence 0,25029 Hz, rapport cyclique 49,97 %, cadence 12,01 éch./s. Affichage automatique confirmé. Aucune qualification de la voie de stimulation.
