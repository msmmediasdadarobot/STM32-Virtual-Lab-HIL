# Rapport de contrôle qualité — Analyseur tamponné 0.17.0

| Contrôle | Résultat |
|---|---|
| Recette physique firmware 0.16.0 | PASS opérateur : 12 000/12 000, 33 transitions B1 stables, 1 000 éch./s sur base interne |
| Premier essai sans transitions stables | INCONCLUSIF conforme au critère |
| Tests Python / Qt offscreen | 106/106 PASS, un avertissement de dépendance pytest |
| Acquisition et transfer | Test avec transport fictif, 100 pages, progression et annulation |
| Interface graphique | Test Qt : verrouillage par mode et confirmation, changement de port, 12 000 points, erreur et annulation |
| Exports CSV/JSON | Tests Qt : 12 000 lignes de mesures CSV ; JSON complet |
| Firmware | Aucun changement ; image 0.16.0 maintenue |
| DUT / câblage | Aucun changement, HIL seule |
| Recette graphique réelle macOS | À effectuer |

## Limites et recommandations
Le tracé est affiché après réception du tampon. Les données PC7 flottantes ne sont pas affichées et ne participent pas au verdict. La cadence nominale n'est pas étalonnée avec une référence indépendante. Le contrôle ne qualifie pas le banc intercartes, et le firmware n'active aucune sortie. Annulation côté PC seulement : une acquisition HIL déjà démarrée se termine seule à sa limite de 12 secondes. L'interface a été testée avec Qt en mode hors écran et transport simulé ; l'affichage macOS et les mesures graphiques réelles restent à valider. Aucun code DUT créé.

## Recette physique des exports et de l’analyseur
Capture opérateur sur macOS : 12 000/12 000, 52 transitions stables, 999/1000/1001 µs, PASS. Les 12 000 triplets (timestamp, B1, PC7) des deux exports CSV/JSON ont été comparés, sans divergence ; verdict et métriques recalculés à partir des données brutes identiques au rapport. PC7 non connecté : non qualifié.
