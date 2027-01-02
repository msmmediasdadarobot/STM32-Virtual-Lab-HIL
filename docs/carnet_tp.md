# Carnet de TP local — STM32 Virtual Lab HIL

## Préparer une séance

Dans **Évaluations → Étudiants**, ajouter un étudiant actif. Dans **Sessions**, créer une session du TP souhaité avec le même groupe.

## Réaliser le travail

1. En mode SIMULATION, arrêter une acquisition éventuellement en cours.
2. Ouvrir **Carnet TP** dans l'en-tête, sélectionner l'étudiant et la session puis **Ouvrir / créer**.
3. Renseigner quatre rubriques guidées : préparation, mesures/observations, analyse, conclusion/travail remis. Le compteur indique le nombre de rubriques renseignées, pas leur qualité.
4. **Ouvrir les instruments** enregistre le brouillon et sélectionne le TP dans la simulation principale sans armer ni démarrer. Réaliser les manipulations manuellement, arrêter l'acquisition et ouvrir à nouveau le même carnet.
5. **Enregistrer le brouillon** permet de reprendre le travail après fermeture de l'application. **Compte rendu PDF** exporte le contenu sauvegardé. Les observations et analyses restent saisies manuellement ; les mesures du modèle sont récupérées dans les conditions ci-dessous. Aucun lien automatique avec une capture physique.
6. **Remettre** enregistre les quatre rubriques (toutes requises) et verrouille définitivement le contenu. La remise est locale, dans le même registre SQLite.

## Captures et justificatifs

1. Depuis un brouillon, cliquer sur **Ouvrir les instruments**. Le bouton supérieur affiche le code étudiant et le TP liés.
2. Régler la consigne, armer et démarrer manuellement. Pour les TP09–TP16, exécuter le scénario adapté. Pour TP01, laisser le signal évoluer suffisamment longtemps pour observer plusieurs fronts.
3. Cliquer sur **Arrêter** : la fenêtre temporelle de l'oscilloscope de référence est enregistrée dans le carnet lié, avant l'arrêt du modèle. Pour ajouter une autre consigne, armer, démarrer puis arrêter à nouveau.
4. Cliquer sur le bouton **Carnet [code] · [TP]** pour retrouver ce brouillon. Dans **Mesures / pièces**, consulter l'aperçu du rapport, sélectionner une capture et exporter ses échantillons ou son tableau de scénario en CSV. Le PDF contient les chronogrammes, les indicateurs, les comparaisons numériques applicables et un extrait des tableaux longs. Une voie incomplète n'est pas mesurée et les écarts sont descriptifs.
5. Utiliser **Ajouter image PNG / JPEG** pour joindre une photo ou une capture d'écran déclarative, et **Supprimer la pièce** pour retirer une pièce du brouillon. Limite : 16 pièces par carnet, 4 Mio chacune ; images normalisées en PNG, 1600 pixels au maximum par dimension après décodage.
6. La commande **Délier**, la sélection d'un autre TP ou le passage en mode réel retire le lien ; quitter l'application ne déclenche pas de capture. Une remise verrouille également les pièces.

La capture correspond à la fenêtre électrique visible ou au scénario simulé, et non à l'intégralité de la manipulation. Les fréquences et rapports cycliques sont estimés sur les échantillons ; certaines fenêtres ne permettent pas une estimation. Les graphiques conservent les extrema par colonne ; les données originales de la fenêtre restent exportables. Les références des scénarios sont celles du résultat exécuté et non d'une consigne éventuellement changée ensuite. Ni les images ni les mesures simulées ne constituent une preuve de résultat matériel.

## Suivre et consulter les remises

Dans **Évaluations → Rapports remis**, retrouver tous les carnets, indépendamment des tentatives HIL. Le tableau de bord affiche le nombre de rapports en attente de note et donne accès à cet onglet. Filtrer par étudiant, session ou état (tous, en attente, notés, brouillons). Les brouillons ne peuvent pas être consultés en détail ni notés.

1. Sélectionner un rapport remis, puis **Consulter**.
2. Cliquer sur **Corriger / noter** ; saisir l'enseignant, une justification et une note manuelle sur 20, puis confirmer explicitement et enregistrer.
3. Consulter **Historique** pour retrouver les corrections précédentes, ou **Exporter PDF** pour obtenir le rapport avec son dernier retour et sa note.
4. L'étudiant retrouve la note et le commentaire dans **Retour enseignant**, en rouvrant le même carnet.
5. Dans **Suivi des TP → Comptes rendus**, consulter la dernière remise par étudiant et TP, avec sa note éventuelle, ou exporter le relevé CSV.

Un rapport remis reste verrouillé. Une correction ultérieure ajoute une entrée à l'historique sans modifier le travail rendu. Les anciens retours sans note restent consultables ; une première note doit être saisie explicitement.

Le carnet et les captures d'évaluation constituent deux registres distincts : aucun carnet ne crée de tentative HIL, de verdict ou de note automatique. La sélection d'identité et le nom de l'enseignant sont déclaratifs ; ce poste n'est pas un service multi-utilisateur authentifié. Ne pas utiliser le registre partagé sur un réseau ni le diffuser sans autorisation. La suppression d'un étudiant est interdite dès qu'un carnet ou une tentative existe ; préférer l'archivage. Le carnet d'un étudiant archivé reste consultable côté enseignant s'il a été remis.
