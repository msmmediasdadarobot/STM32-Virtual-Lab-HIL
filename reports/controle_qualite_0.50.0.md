# Rapport de contrôle qualité — Espace enseignant Web 0.50.0

## Périmètre et décisions

Lot 0.50 prévu par la feuille de route hybride, construit sur le commit d5bc1685971b189623d321cd337d09aa84427125 (0.49.0). Tableau de bord, effectifs actuels et suivi par séance, liste paginée filtrable des remises, lecture des contenus/pièces, correction /20 historisée, export CSV filtré. Les services RegisterAccess, NotebookAccess, NotebookStore et AuthStore existants sont réutilisés ; aucune migration du schéma ni modification du firmware, des critères scientifiques ou des modèles de simulation.

La gestion des comptes et la création des séances restent dans Desktop. Le suivi des effectifs utilise l'appartenance et le statut actif actuels et conserve les remises historiques hors effectif. L'état « Non remis » ne révèle pas l'existence d'un brouillon. Seuls les carnets remis sont compris dans les listes, les corrections et les exports.

## Vérifications exécutées dans l'environnement Linux

- **34 tests unittest réussis** : 1 scénario HTTP enseignant (cinq sous-scénarios), 15 tests du moteur carnet, 18 tests du registre pédagogique.
- **3 scénarios HTTP préexistants réussis**, appelés directement : parcours étudiant avec remise/pièces, workflow correcteurs scientifiques, TLS loopback.
- **26 cas du simulateur Web préexistants réussis**, appelés directement : 16 TP nominaux, 8 scénarios de défaut, mesures et indépendance des états, réduction de tracé.
- Le nouveau scénario couvre les restrictions par rôle, les brouillons, l'échappement HTML, les filtres, la pagination invalide, les exports protégés et l'injection de formule CSV, CSRF/origine, note hors domaine/non finie, confirmation, retour obligatoire, contrôle d'empreinte, refus de révision obsolète, historique de corrections et visibilité des notes dans le carnet étudiant et la base commune.
- Aucun verdict HIL ni note automatique créé. Données d'essai synthétiques exclusivement.

## Limites et recette restante

La suite pytest complète, les interfaces Qt et les tests navigateur natif ne sont pas exécutables dans cet environnement (pytest et PySide6 absents). Les tests HTTP et moteurs précités ne constituent pas une qualification matérielle, une validation LAN sous charge ni une recette macOS/Windows. La version 0.49 a son propre rapport historique ; aucun résultat scientifique ou matériel historique n'est réattribué au logiciel actuel. Tester le parcours enseignant dans un navigateur sur le poste institutionnel, avec des comptes de test, avant mise en service collective.
