# Contrôle qualité — application PC 0.36.0

| Contrôle exécuté | Résultat |
|---|---|
| Évaluation avancée TP09/13/15/16 | 19/19 |
| Évaluation communications | 12/12 |
| Évaluation analogique et 22 démonstrations | 13/13 |
| Évaluation PWM | 10/10 |
| Recette universelle | 8/8 |
| Compilation syntaxique Python | PASS |

62 tests unitaires ciblés réussis. Les 22 scénarios intégrés donnent les verdicts attendus.

Résultats synthétiques : TP09 nominal 100 blocs, erreur maximale des moyennes 0,3663 mV ; défaut bloc 50 manquant. TP13 nominal erreur maximale 0,00775 cm ; défaut absence d'écho à 50 cm. TP15 nominal erreur finale 0,00177 °C, établissement observé à 8,7 s ; défaut chauffage désactivé, erreur 25 °C. TP16 nominal latence maximale 3 ms ; défaut 28 ms au 51e événement.

Les tests couvrent également pertes déclarées, défaut de moyenne ADC, taille des blocs, fronts incohérents, fenêtre ultrason trop courte, dépassement PID, échantillon final manquant, période RTOS erronée et doublons.

## Limites et recette opérateur

La version ne change ni firmware, ni protocole série, ni protections. Les nouveaux évaluateurs traitent des valeurs déclarées, sans authentifier l'origine, l'incertitude, la synchronisation ou le comportement entre les points. Le modèle RTOS ne permet pas de valider l'exécution d'un véritable noyau.

Qt/PySide6, pyqtgraph, pytest et pyserial ne sont pas disponibles dans l'environnement de contrôle : pas de recette graphique ni suite pytest intégrale. À vérifier sur macOS : les huit nouvelles démonstrations, les onglets graphiques, le filtre et l'export JSON. Les rapports exportés sont distincts des fichiers de capture.
