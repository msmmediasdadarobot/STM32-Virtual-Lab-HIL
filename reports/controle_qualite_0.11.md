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
| Couplage électrique DUT–HIL | Observation fonctionnelle réussie ; qualification électrique complète non démontrée |

## Limites et recommandations

La confirmation opérateur est un garde logiciel, non une vérification électrique. Le transport série reste à cadence faible ; pas de chronométrie précise de fronts ni de mesure de PWM rapide. Aucun code DUT livré. Le firmware conserve les sorties de laboratoire désactivées. La suite de tests utilise des fixtures hors matériel. La capture réelle de la DUT est confirmée par la preuve opérateur ci-dessous. Rapport distinct de contrôle de développement, non certification tierce.


## Recette réelle DUT vers HIL — 1er janvier 2027

Preuve opérateur : capture de l'analyseur réel D1 sur macOS, mode observation DUT, port /dev/cu.usbmodem1203, 240 échantillons demandés et reçus, 10 transitions stables, aucun verdict étudiant. Cinq impulsions sont visibles sur environ 20 secondes. Estimations graphiques : période 4 s, fréquence 0,25 Hz, rapport cyclique 50 %, cohérentes avec le programme de qualification demandé. L'acquisition fonctionnelle est réussie ; les valeurs ne sont pas des mesures métrologiques ni une validation indépendante du code DUT. L'interface protégée est déclarée vérifiée par la case opérateur ; aucune mesure électrique ni rapport de protection n'a été fourni. Le CSV/JSON brut est demandé pour analyse quantitative ultérieure. Aucune activation des sorties HIL ni qualification globale du banc.
