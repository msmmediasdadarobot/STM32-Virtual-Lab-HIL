# Contrôle qualité — application PC 0.35.0

## Contrôles exécutés

| Contrôle | Résultat |
|---|---|
| Tests du nouveau moteur UART/I²C/SPI | 12/12 |
| Tests analogiques et 14 démonstrations intégrées | 13/13 |
| Tests PWM | 10/10 |
| Tests recette universelle | 8/8 |
| Compilation syntaxique Python (modules et tests) | PASS |

Total : 43 tests unitaires ciblés réussis. Les 14 démonstrations (7 TP × nominal/défaut) retournent les verdicts attendus. Tests de trame UART, retour modulo 256, I²C signé et NACK de fin, SPI MISO indifférent sur les octets non utiles, capture incomplète, perte, données invalides et rejet d'un rapport réimporté.

## Périmètre

Aucun fichier firmware, protocole série ou protection HIL modifié. La branche contient des évaluateurs hors ligne ; ils ne pilotent pas de matériel. L'extraction automatique des bits depuis les fronts électriques reste hors périmètre. La provenance, la chronologie et le câblage ne sont pas authentifiés.

## Recette opérateur à effectuer

- En Simulation, ouvrir Démo évaluation et tester TP10/11/12 nominal puis défaut.
- Activer le filtre des résultats non conformes ; vérifier que les écarts restent visibles.
- TP14 défaut : graphique en ms, point rouge à 2,5 ms.
- TP06 défaut : point rouge à 80 %, bande de tolérance.
- TP07 et TP08 défaut : points rouges et onglet Erreur max ; seuil 60 mV.
- Exporter un résultat JSON distinct du fichier d'entrée.

PySide6, pyqtgraph, pyserial et pytest ne sont pas installés sur l'environnement de développement utilisé pour ces contrôles ; aucune recette Qt ni exécution de la suite pytest complète n'y a été réalisée. Le contrôle syntaxique ne remplace pas la recette graphique sur macOS.
