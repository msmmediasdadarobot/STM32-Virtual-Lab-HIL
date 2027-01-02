# Contrôle qualité — application PC 0.40.0

| Contrôle | Résultat |
|---|---|
| Registre, import collectif et évaluateurs existants | 108/108 |
| Carnet étudiant, migration, verrouillage, retour et séparation des notes | 11/11 |
| Compilation syntaxique Python | PASS |
| Tests graphiques Qt | 6 non exécutés (PySide6 absent) |

119 tests logiciels réussis. Aucun firmware, protocole série, protection électrique ni barème de capture modifié. Le schéma conserve les tables antérieures et ajoute la table des carnets.

## Choix et limites

Un carnet par étudiant et session, quatre rubriques textuelles, sauvegarde manuelle et confirmation de fermeture ; révision optimiste contre les écrasements. Remise irréversible, un retour enseignant. Les identités sont déclaratives, pas d'authentification ni de transfert réseau. La saisie n'est pas une acquisition HIL ; la progression indique uniquement le remplissage. L'accès aux instruments est réservé à la simulation au repos ; aucun démarrage automatique. Les carnets ne sont ni évalués ni notés automatiquement et ne modifient pas le relevé basé sur les tentatives externes. L'ajout d'un carnet protège l'étudiant de la suppression. L'export PDF et les dialogues restent à tester sur macOS.

## Recette opérateur

Créer une session fictive TP01 pour G1 puis ouvrir le carnet d'un étudiant actif. Renseigner la préparation, ouvrir les instruments, armer/démarrer puis arrêter. Rouvrir le carnet, vérifier sa persistance et compléter les trois autres rubriques. Exporter le PDF brouillon. Remettre et vérifier le verrouillage. Dans Évaluations, consulter Travaux remis, enregistrer un retour pédagogique, exporter le PDF et rouvrir le carnet. Vérifier que le tableau des notes reste inchangé. Redémarrer et constater la conservation des données.
