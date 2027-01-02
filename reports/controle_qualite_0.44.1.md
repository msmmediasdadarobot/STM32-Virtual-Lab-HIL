# Rapport de contrôle qualité — Correctif 0.44.1

Date : 2 janvier 2027.

## Incident

Sur macOS, après une mise à jour et une installation éditable réussies de 0.44.0, le lancement `python -m stm32_hil` échouait avec `ModuleNotFoundError: No module named 'stm32_hil.auth'`.

## Cause et correction

La comparaison entre l'arbre GitHub du commit a9cc2cc et la copie de développement a montré quatre fichiers absents (auth.py, auth_ui.py, access.py et test_auth.py) et trois fichiers pédagogiques non synchronisés (pedagogy.py, pedagogy_ui.py, notebook_ui.py). Le correctif restaure les quatre fichiers existants et synchronise les trois fichiers avec l'interface authentifiée. Il ne supprime ni ne réinitialise les bases locales, les comptes, les 16 TP ou le firmware.

## Validation

Une copie propre a été reconstituée à partir du manifeste des fichiers du dépôt, en comparant les SHA Git des fichiers inchangés et en y appliquant exclusivement le correctif. Les deux documents Word contractuels ne sont pas nécessaires à la recette logicielle et ont été exclus de cette copie temporaire.

- 423 tests réussis, 93 sous-tests réussis, 0 échec (Linux, PySide6 offscreen).
- Avertissement de dépréciation du plugin anyio sans échec.
- Nouveau test de lancement du package : répertoire utilisateur temporaire, initialisation du compte enseignant, fenêtre principale et ouverture de Recherche scientifique. PASS.
- Compilation Python : PASS.

La recette native du correctif sur macOS reste à confirmer par l'opérateur. Le rapport 0.44.0 concernait la copie de développement ; le défaut de synchronisation du dépôt est désormais corrigé.
