# Contrôle qualité — application PC 0.38.1

## Anomalie signalée

L'opérateur a signalé un tableau Étudiants vide après une tentative d'ajout sur macOS. La lecture du code 0.38.0 révèle un risque de destruction des contrôles Qt appartenant à la boîte de dialogue avant la lecture de leurs valeurs. Le traceback macOS n'a pas été fourni ; cette cause reste à confirmer sur le poste.

## Correctifs

- Exécuter l'écriture SQLite dans le dialogue vivant, avant son acceptation.
- Conserver la saisie et afficher les erreurs de validation et d'écriture dans le formulaire.
- Actualiser et sélectionner la ligne enregistrée et confirmer le succès.
- Appliquer le même mécanisme à la modification d'étudiant, à la création de session et à la revue pédagogique.
- Conserver les données existantes sans migration. Aucun changement du firmware ni des protections HIL.

## Contrôles

| Contrôle | Résultat |
|---|---|
| Moteur pédagogique et évaluateurs hors ligne, recette universelle | 96/96 réussis |
| Compilation syntaxique Python | PASS |
| Régression GUI : ajout/persistance, doublon/correction, modification/session | 3 tests ajoutés, non exécutés (PySide6 absent) |

## Recette macOS à réaliser

1. Ajouter un étudiant fictif avec un code inédit et les quatre champs renseignés ; constater la ligne sélectionnée et la confirmation.
2. Réutiliser le même code : vérifier l'erreur visible et la conservation de la saisie, corriger le code et enregistrer.
3. Modifier le nom, créer une session, fermer et rouvrir le laboratoire ; vérifier la persistance.
4. Facultativement : lancer `python -m unittest discover -s tests -p 'test_pedagogy_ui.py'` dans l'environnement virtuel macOS.
5. En cas d'échec, conserver le message du formulaire et le traceback du terminal. Ne pas supprimer le registre.
