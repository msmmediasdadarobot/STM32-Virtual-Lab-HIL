# Rapport de contrôle qualité — Diagnostic tamponné 0.16.0

| Contrôle | Résultat |
|---|---|
| Export évaluation PC 0.15 | Confirmé compatible par journal opérateur |
| Tests Python Qt offscreen | 102/102 réussis ; avertissement pytest de dépendance |
| Tests C hôte | 4 campagnes PASS, dont tampon 12 000, wrap, limites et pagination |
| ARM Cortex-M4 | Build réussi, binaire reproductible ; vérification checksum HEX, vecteurs et réserve de pile du linker |
| Intégrité transfert | Tests transport fictif sur 100 pages, refus index invalide, horodatage et cadence |
| Cadence et liaison physique | Recette B1 à réaliser sur HIL seule |
| DUT | Aucun code fourni, aucune connexion nécessaire |

## Limites
Le code utilise une interruption SysTick et un compteur TIM2 libre, non une capture matérielle des fronts ni DMA. Documentation de référence ST RM0351, RCC et timers ; horloge HSI16 non étalonnée. La cadence réelle est à confirmer. Le contrôle temporel détecte des écarts de timestamp mais ne garantit pas l'absence de fronts non observés. Image non testée sur carte à ce stade. PC7 flottant en recette B1, exclu du verdict. Pas de graphique tamponné dans cette version, export CLI JSON/CSV. Aucun stimulus actif. Contrôle de développement distinct.
