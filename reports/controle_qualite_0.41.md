# Contrôle qualité — application PC 0.41.0

## Périmètre
- Retour utilisateur : rapport TP01 de E004 remis, liste des évaluations HIL vide. La remise locale et les tentatives HIL sont des objets indépendants ; cette situation n'établit pas une perte des données.
- La version 0.40.0 a été validée par l'utilisateur sur son poste. Cette version ajoute un accès direct aux remises et une correction pédagogique manuelle, avec historique.
- Aucun changement au firmware 0.31.0, à la liaison série, aux sorties physiques ni aux critères HIL.

## Contrôles
- Migration SQLite additive sans modification du contenu des carnets existants ; anciens retours sans note conservés.
- Note explicite de 0 à 20, zéro distinct d'une absence de note ; commentaire et enseignant requis ; contrôle de révision concurrente.
- Tests de conservation du contenu, historique, filtres, dernière remise par TP (brouillon exclu), CSV distinct et absence de tentative HIL créée par la notation.
- Compilation Python : réussie.
- Suite ciblée des modules carnet, registre, suivi, évaluations numériques, analogiques, PWM, bus et reçu universel : 130 tests comptabilisés, 123 réussis, 7 Qt ignorés (PySide6 absent).
- Découverte de la suite complète non concluante : pytest et PySide6 non installés sur l'environnement de contrôle. 31 modules non importables (28 pytest, 3 Qt) ; pas de validation intégrale ni d'essai réel de l'interface 0.41.0.

## Recette locale à effectuer
1. Fermer l'application, sauvegarder la base pédagogique, mettre à jour la branche et relancer.
2. Ouvrir Évaluations → Rapports remis : le rapport E004/TP01 doit apparaître sans réimportation JSON.
3. Filtrer les rapports en attente, consulter et corriger un rapport d'essai avec note et commentaire, puis vérifier les compteurs.
4. Rouvrir le carnet : vérifier le retour et la note. Modifier la note côté enseignant et consulter l'historique.
5. Vérifier les deux relevés indépendants, le PDF et la persistance après fermeture.

## Limites
Registre local déclaratif, sans authentification de l'identité ni partage réseau sécurisé. Aucune note automatique, combinaison de notes ou qualification HIL-DUT. Les mesures du carnet restent déclaratives ; la capture automatique d'instruments n'est pas implémentée ici.
