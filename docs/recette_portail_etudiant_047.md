# NucleoLab — Espace étudiant Web 0.47.0

## Accès
Depuis le dossier du dépôt sur la branche feature/l0-l1-mvp, activer l'environnement Python existant et démarrer le portail avec `python -m stm32_hil.local_portal`. Ouvrir http://127.0.0.1:8766/. Se connecter à un compte étudiant actif et modifier le mot de passe temporaire si demandé.

## Navigation
- **Tableau de bord** : nombre de TP de référence, séances affectées, brouillons, remises et corrections enregistrées.
- **Mes séances** : ouvrir une séance de son groupe, lire sa fiche et consulter son carnet lorsqu'il existe.
- **Catalogue des TP** : les 16 fiches de référence du noyau commun, indépendamment des affectations ; objectif, préparation, expérience, analyse, résultat attendu, livrable, paramètres et voies. Les références pédagogiques ne constituent pas des mesures physiques nouvelles.
- **Mes carnets** : consultation des carnets personnels enregistrés dans Desktop, de leur état, de la note manuelle éventuelle et du retour pédagogique.
- **Déconnexion** : clôture de la session Web.

Les fiches se prêtent à l'impression via le navigateur. Les données et la base restent locales. Les services existants gèrent les droits et la provenance. Le portail ne crée aucun carnet à la consultation. L'expérimentation, la rédaction, la remise et la correction restent dans Desktop à cette version. Aucun pilotage physique ni simulation interactive depuis le Web.

## Recette opérateur
1. Vérifier les quatre liens de navigation et le numéro de version 0.47.0 en pied de page.
2. Ouvrir le catalogue et les fiches TP01 et TP16.
3. Ouvrir une séance affectée ; contrôler l'objectif et le travail à remettre.
4. Ouvrir un carnet personnel s'il existe ; vérifier état, note et retour en comparaison avec Desktop.
5. Se déconnecter ; vérifier le retour à l'écran de connexion.
