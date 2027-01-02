# Contrôle qualité — application PC 0.37.0

| Contrôles exécutés | Résultats |
|---|---|
| Évaluation numérique TP01–05 | 16/16 |
| Évaluation avancée | 19/19 |
| Évaluation communications | 12/12 |
| Évaluation analogique/démonstrations | 13/13 |
| Évaluation PWM | 10/10 |
| Recette universelle hors ligne | 8/8 |
| Compilation syntaxique Python | PASS |

78 tests unitaires ciblés réussis. Les 32 scénarios intégrés (TP01 à TP16, nominal et défaut) ont les verdicts attendus. La compatibilité des verdicts historiques TP01–TP04 est vérifiée sur les huit démonstrations correspondantes.

Défauts synthétiques : TP01 duty 70 % au cinquième cycle ; TP02 délai 60 ms au dixième stimulus ; TP03 impulsion manquante au dixième stimulus ; TP04 période 1100 µs sur 100 cycles (909,09 Hz) ; TP05 lecture 550 Hz pour la consigne 500 Hz. Les tests couvrent impulsion incomplète, fenêtre insuffisante, absence de fronts, perte déclarée, canal interdit, consigne ou lecture manquante, mauvaise fréquence de stimulus et doublons.

Les contraintes TP05 (10 cycles et 10 lectures, stimulus ±1 %) et l'espacement strictement supérieur à 50 ms pour TP02 explicitent les conditions de la recette hors ligne, sans changer l'ancien évaluateur. Les verdicts ne compensent pas l'incertitude instrumentale. L'association temporelle des lectures TP05 à chaque cycle n'est pas authentifiée.

Le firmware 0.31.0, le protocole série et les protections restent inchangés. Aucun accès matériel effectué. La suite pytest complète et le rendu graphique Qt n'ont pas été exécutés, car pytest, PySide6, pyqtgraph et pyserial ne sont pas installés dans cet environnement.

## Recette opérateur

Dans Simulation, Démo évaluation : tester TP01–TP05 nominal et défaut ; observer les graphiques des cycles, les latences ou les lectures, le filtre des résultats non conformes ; exporter les rapports JSON. Les trois ateliers complémentaires ne sont pas inclus dans les 32 démonstrations.
