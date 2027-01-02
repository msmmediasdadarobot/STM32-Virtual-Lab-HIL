# Carnet de TP local — STM32 Virtual Lab HIL

## Préparer une séance

Dans **Évaluations → Étudiants**, ajouter un étudiant actif. Dans **Sessions**, créer une session du TP souhaité avec le même groupe.

## Réaliser le travail

1. En mode SIMULATION, arrêter une acquisition éventuellement en cours.
2. Ouvrir **Carnet TP** dans l'en-tête, sélectionner l'étudiant et la session puis **Ouvrir / créer**.
3. Renseigner quatre rubriques guidées : préparation, mesures/observations, analyse, conclusion/travail remis. Le compteur indique le nombre de rubriques renseignées, pas leur qualité.
4. **Ouvrir les instruments** enregistre le brouillon et sélectionne le TP dans la simulation principale sans armer ni démarrer. Réaliser les manipulations manuellement, arrêter l'acquisition et ouvrir à nouveau le même carnet.
5. **Enregistrer le brouillon** permet de reprendre le travail après fermeture de l'application. **Compte rendu PDF** exporte le contenu sauvegardé. Les mesures sont saisies manuellement ; aucun lien automatique avec une capture physique.
6. **Remettre** enregistre les quatre rubriques (toutes requises) et verrouille définitivement le contenu. La remise est locale, dans le même registre SQLite.

## Suivre et consulter les remises

Dans **Évaluations → Rapports remis**, retrouver tous les carnets, indépendamment des tentatives HIL. Le tableau de bord affiche le nombre de rapports en attente de note et donne accès à cet onglet. Filtrer par étudiant, session ou état (tous, en attente, notés, brouillons). Les brouillons ne peuvent pas être consultés en détail ni notés.

1. Sélectionner un rapport remis, puis **Consulter**.
2. Cliquer sur **Corriger / noter** ; saisir l'enseignant, une justification et une note manuelle sur 20, puis confirmer explicitement et enregistrer.
3. Consulter **Historique** pour retrouver les corrections précédentes, ou **Exporter PDF** pour obtenir le rapport avec son dernier retour et sa note.
4. L'étudiant retrouve la note et le commentaire dans **Retour enseignant**, en rouvrant le même carnet.
5. Dans **Suivi des TP → Comptes rendus**, consulter la dernière remise par étudiant et TP, avec sa note éventuelle, ou exporter le relevé CSV.

Un rapport remis reste verrouillé. Une correction ultérieure ajoute une entrée à l'historique sans modifier le travail rendu. Les anciens retours sans note restent consultables ; une première note doit être saisie explicitement.

Le carnet et les captures d'évaluation constituent deux registres distincts : aucun carnet ne crée de tentative HIL, de verdict ou de note automatique. La sélection d'identité et le nom de l'enseignant sont déclaratifs ; ce poste n'est pas un service multi-utilisateur authentifié. Ne pas utiliser le registre partagé sur un réseau ni le diffuser sans autorisation. La suppression d'un étudiant est interdite dès qu'un carnet ou une tentative existe ; préférer l'archivage. Le carnet d'un étudiant archivé reste consultable côté enseignant s'il a été remis.
