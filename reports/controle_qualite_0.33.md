# Rapport de contrôle qualité — application PC 0.33.0

## Périmètre

Évaluateur PWM hors ligne TP06/TP14, intégration au parcours d'import JSON, guide et exemples. Aucun changement du firmware 0.31.0, des autorisations HIL, de la stimulation réelle ou des exigences électriques.

## Vérifications

- Dix tests unitaires de l'évaluateur : réussite (nominal, défaut, incertitude, données insuffisantes, pertes, format, doublons et export).
- Les quatre campagnes synthétiques donnent respectivement PASS/FAIL pour TP06 et TP14.
- Huit tests de la recette universelle existante : réussite.
- Compilation syntaxique Python : réussite.
- L'interface graphique et la suite globale ne sont pas exécutées dans l'environnement de développement actuel, dépourvu des dépendances GUI et pytest. La recette visuelle sur macOS reste à réaliser.

## Choix et limites

Les trois consignes par TP, dix cycles minimum, ainsi que les tolérances de fréquence TP06 (±1 %) et période/impulsion TP14 (19–21 ms, ±50 µs) constituent des critères pédagogiques explicites de cette version. Ils ne sont pas des spécifications constructeur du servomoteur. La règle de ±2u tient compte des deux fronts d'une durée, sous l'hypothèse d'une borne absolue déclarée. Le rapport ne prouve pas l'origine physique des fronts ni le respect du stimulus ; aucune qualification HIL–DUT n'est accordée.

## Recette opérateur

Importer les quatre fichiers de démonstration sans carte, vérifier les verdicts et exporter un rapport distinct. Vérifier l'import de l'ancien exemple TP01 afin de contrôler la non-régression du parcours graphique. Le mode réel demeure verrouillé.
