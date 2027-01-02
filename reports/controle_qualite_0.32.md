# Rapport de contrôle qualité — application 0.32.0

## Résultats
- Le journal opérateur macOS confirme l'identification réelle et SAFE_IDLE du firmware 0.31.0.
- Huit tests unitaires du nouveau consolidateur réussis : campagne nominale, doublon de capture B1 malgré reformatage, fichier manquant, FAULT, mauvaise version, STOP absent, données PWM/ADC/B1 altérées, mauvais type de recette.
- L'outil est exclusivement hors ligne ; aucun accès série ou commande d'activation.
- Firmware 0.31.0 inchangé. Les sorties générales de laboratoire restent verrouillées.

## Limites
La suite complète Python (258 tests avant cette livraison) n'a pas été rejouée
dans le nouvel environnement dépourvu de pytest, PySide6, pyqtgraph et pyserial.
Les huit essais du nouveau module sont exécutés avec unittest et des données
synthétiques. La campagne physique ultérieure est documentée séparément dans recette_physique_universelle_031.md (résultats opérateur, 6/6 PASS).
Les empreintes SHA-256 servent à référencer les fichiers, pas à authentifier leur
origine. Deux acquisitions B1 différentes sont requises. La vérification ne
qualifie aucune liaison HIL–DUT et ne vérifie ni la chronologie physique ni la
calibration. L'identité de la carte et les montages restent sous contrôle opérateur.
