# NucleoLab — Espace enseignant Web 0.50.0

## Accès

Lancer le portail depuis le dossier du dépôt et l'environnement Python habituel :

```bash
python -m stm32_hil.local_portal
```

Ouvrir http://127.0.0.1:8766 et se connecter avec le compte enseignant existant. Le portail utilise le même registre pédagogique que l'application Desktop.

## Tableau de bord et suivi

1. Le tableau de bord indique les effectifs actifs, les séances, les carnets remis, à corriger et corrigés.
2. Dans **Séances et groupes**, ouvrir une séance : la liste des étudiants actuellement affectés indique « Non remis », « Remis » ou « Corrigé ». Les remises des étudiants ayant changé de groupe ou ayant été archivés restent consultables séparément. L'état « Non remis » ne distingue pas un brouillon d'un carnet non commencé.
3. Dans **Carnets remis**, filtrer par groupe, séance, TP et état de correction. Les résultats sont paginés par 50. Le relevé CSV contient toutes les remises correspondant aux filtres, avec les notes manuelles, les correcteurs et les dates UTC ; aucun texte du carnet ni pièce jointe ne figure dans le relevé.
4. Ouvrir un carnet pour lire les rubriques remises et consulter ou télécharger ses pièces. La consultation vérifie leur empreinte SHA-256 ; les captures sont identifiées comme simulations et les images fournies restent non authentifiées.

## Correction manuelle

1. Saisir une note entre 0 et 20 (deux décimales maximum) et un retour pédagogique.
2. Cocher la confirmation et enregistrer.
3. Le retour et la note deviennent visibles dans le carnet étudiant Web et le registre Desktop. Une nouvelle correction ajoute une entrée dans l'historique sans effacer la précédente.
4. Si un collègue a corrigé le carnet depuis son ouverture, le serveur refuse la révision obsolète. Consulter la nouvelle correction avant toute nouvelle saisie.

Le contenu du carnet remis et les pièces restent verrouillés. Seuls les carnets remis peuvent être consultés ou corrigés par l'enseignant Web.

## Périmètre

Les notes de compte rendu, les verdicts HIL et les cotations scientifiques /100 constituent trois registres distincts. La coordination scientifique reste directement accessible dans sa rubrique dédiée. La gestion des comptes, l'affectation des séances, le matériel et les fichiers source de recherche demeurent dans Desktop. Conserver les exports nominatifs sur le poste institutionnel autorisé. Aucun pilotage du firmware ou du port série n'est accessible depuis le portail.
