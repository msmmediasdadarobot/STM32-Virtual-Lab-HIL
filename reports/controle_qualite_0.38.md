# Contrôle qualité — application PC 0.38.0

| Contrôle exécuté | Résultat |
|---|---|
| Registre pédagogique | 18/18 |
| Évaluation numérique | 16/16 |
| Évaluation avancée | 19/19 |
| Communications | 12/12 |
| Analogique et démonstrations | 13/13 |
| PWM | 10/10 |
| Recette universelle | 8/8 |
| Compilation syntaxique Python | PASS |

96 tests unitaires ciblés réussis. Les contrôles du registre couvrent les 16 TP, captures et rapports (nominal/défaut), la persistance SQLite, l'archive binaire identique, doublons, groupes/TP incompatibles, barème, exclusion des démonstrations et verdicts inconclusifs, revue explicite, révocation, historique, dernières tentatives externes, neutralisation des formules CSV et validation du format.

## Choix et limites

Le registre est un fichier SQLite indépendant. Les notes sont proposées suivant le verdict et validées manuellement ; une moyenne descriptive ne constitue pas la note officielle du module. La provenance des rapports est déclarative ; aucune signature, authentification des enseignants, autorisation multi-utilisateur ou acquisition HIL qualifiée n'est fournie. Les rapports de résultat sont archivés comme déclarés ; seules les captures sont recalculées. L'import manuel depuis les fichiers exportés conserve leur séparation avec les captures.

Aucune modification du firmware, des sorties, du protocole série ou des protections. Pas de migration des sessions antérieures. Le registre est destiné à un poste local, pas au partage simultané en réseau.

Qt/PySide6, pyqtgraph, pytest et pyserial ne sont pas disponibles dans l'environnement de contrôle. Le rendu GUI et PDF, l'impression, et la suite pytest complète restent à vérifier sur macOS. Le moteur SQLite, l'importation et les exportations CSV ont été testés.

## Recette opérateur

Créer des étudiants fictifs et une session TP01, importer un rapport synthétique PASS et un FAIL ; vérifier l'absence de note, les verdicts, l'historique, le refus de doublon et les exports CSV/PDF. Réouvrir le logiciel et vérifier la persistance. Pour tester la revue de note, utiliser une capture externe d'essai explicitement identifiée et ne pas employer de véritables données d'étudiants dans cette recette.
