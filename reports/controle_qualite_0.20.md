# Contrôle qualité 0.20.0 — Acquisition analogique locale

| Contrôle | Résultat |
|---|---|
| Export PWM 0.19 | Recalcul 3/3 PASS ; STOP confirmé ; UI réelle non déductible du fichier seul |
| Tests Python / Qt | 123/123 PASS, un avertissement d'une dépendance pytest |
| Campagnes C | 5/5 PASS, dont nouveau buffer analogique et garde de commande |
| Compilation ARM Cortex-M4 | Deux builds, BIN et HEX identiques |
| Transport | Tests de 10 pages, rejeu de page invalide, garde de firmware et isolement, STOP |
| GUI | Test Qt hors écran : garde, mesures, 1 000 points, CSV/JSON ; rendu inspecté sur signal simulé |
| Recette physique analogique | À effectuer sur HIL seule |
| Brochage | DS10198 tableau 16, UM1724 tableau 32, RM0351 ADC/DAC/GPIO |

## Limites
ADC échantillonné par logiciel à 1 kHz nominal, sans DMA ni déclenchement matériel ADC, DAC alterné logiciellement. Sortie limitée dans le temps par bornes logicielles Timer/SysTick/itérations ; pas de chaîne de protection matérielle indépendante. Référence 3,3 V et horloge nominales, sans étalonnage externe. Le contrôle vérifie le rapport ADC/DAC local avec marges ±120 codes, pas la précision absolue. Aucun raccordement DUT et aucun verdict étudiant. Tests hôte/Qt ne prouvent pas l'accès aux registres sur carte ; recette réelle requise. Le rendu a été contrôlé avec des données simulées, pas présenté comme une mesure physique. Firmware dédié 0.20.0, les images numériques précédentes restent disponibles.

## Recette opérateur
Interface réelle macOS et acquisition 1000/1000 confirmées, CSV et JSON comparés sur tous les points et tensions nominales. Cadence 999,999 éch./s, intervalles 999–1001 µs, DAC libéré, STOP confirmé. FAIL : 50 Hz, saturation aux rails, 49 fronts montants/50 descendants, médianes des phases 2421 et 1109,5 codes. Cause non établie : entrée flottante ou défaut de la boucle/du DAC possibles. Le Vpp négatif résultait de la différence des médianes de phases ; calcul corrigé en 0.20.1.
