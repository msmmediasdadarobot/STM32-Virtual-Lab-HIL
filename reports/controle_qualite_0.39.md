# Contrôle qualité — application PC 0.39.0

## Résultats

| Contrôle | Résultat |
|---|---|
| Registre et évaluations hors ligne existantes | 96/96 |
| Import collectif, XLSX/CSV, atomicité, filtrage, archivage et suivi, fiches | 12/12 |
| Tests graphiques PySide6 (formulaires et nouveaux filtres) | 4 non exécutés : PySide6 indisponible |
| Compilation syntaxique Python | PASS |

108 tests réussis ; le test XLSX a été exécuté avec openpyxl 3.1.5. Aucun firmware, protocole ou accès matériel modifié. Le schéma SQLite existant est conservé, notamment son champ active.

## Décisions et limites

- CSV UTF-8 natif ; XLSX optionnel via openpyxl. Première feuille, texte uniquement, pas de formule. Import transactionnel sans remplacement, même pour les archivés.
- Suppression irréversible limitée aux étudiants sans tentative ; l'archivage est réversible et maintient les preuves.
- Relevé par TP : dernière tentative externe importée, toutes sessions confondues ; note résultant de la dernière revue explicite. Moyenne descriptive sur les TP notés, pas une note officielle. Aucun résultat synthétique comptabilisé.
- Le filtrage de promotion concerne les affectations actuelles ; les sessions historiques restent identifiées par groupe, sans cloisonnement automatique des promotions.
- Les fiches utilisent le catalogue de simulation et ne remplacent pas les protocoles de réception des campagnes hors ligne ni une qualification matérielle.
- Rendu Qt et export PDF non testés sur cet environnement ; recette graphique macOS requise. La validation opérateur 0.38.1 confirme l'ajout de deux étudiants, pas encore la persistance après fermeture.

## Recette opérateur

Exporter un modèle CSV ; saisir deux codes fictifs distincts, importer et vérifier l'aperçu et le tableau. Réimporter le même fichier et constater le refus sans doublons. Tester la recherche par code, le groupe et la promotion. Archiver et réactiver un étudiant. Supprimer uniquement une fiche fictive sans historique. Ouvrir le suivi et le relevé CSV : les démonstrations ne donnent pas de note. Consulter les fiches TP01, TP07, TP15 et TP16 ; redémarrer et vérifier la persistance. Pour XLSX, installer openpyxl si nécessaire et conserver les codes sous forme de texte. 
