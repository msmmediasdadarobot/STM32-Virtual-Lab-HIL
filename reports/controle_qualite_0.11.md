# Rapport de contrôle qualité — Application PC 0.11.0

| Contrôle | Résultat |
|---|---|
| Ouverture application 0.10.1 sur macOS | Confirmée par capture opérateur |
| Analyseur réel pré-recette D1/B1 sur macOS | 120/120, accord 100 %, 4 transitions, PASS |
| Suite Python Qt offscreen | 77/77 tests réussis |
| Observation D1 indépendante de B1 | Test transport fictif : échantillons D1 et statut OBSERVATION, aucun PASS étudiant |
| Verrouillage du bouton Capturer | Confirmation explicite, réinitialisation au changement de mode, verrouillage durant capture |
| Export | CSV D1 seul, JSON avec mode distinct |
| Firmware | Aucun changement ; conserver 0.9.0-d1-input |
| Couplage électrique DUT–HIL | Non qualifié ; essai réel à réaliser après vérification de la protection |

## Limites et recommandations

La confirmation opérateur est un garde logiciel, non une vérification électrique. Le transport série reste à cadence faible ; pas de chronométrie précise de fronts ni de mesure de PWM rapide. Aucun code DUT livré. Le firmware conserve les sorties de laboratoire désactivées. La suite de tests utilise des fixtures hors matériel. La capture réelle de la DUT reste à réaliser. Rapport distinct de contrôle de développement, non certification tierce.
