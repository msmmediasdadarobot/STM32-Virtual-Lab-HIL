# NucleoLab — Carnets numériques Web 0.49.0

## Parcours étudiant
1. Se connecter au portail local avec un compte actif dont le mot de passe temporaire a été changé.
2. Dans **Mes séances**, ouvrir une séance affectée et choisir **Créer mon carnet**. Un carnet unique par étudiant et séance est créé ; un carnet existant est rouvert.
3. Rédiger les quatre rubriques (préparation, mesures/observations, analyse, conclusion). Chaque rubrique accepte jusqu’à 20 000 caractères. Identifier les observations simulées et les mesures physiques déclarées, sans les confondre.
4. Cliquer sur **Enregistrer le brouillon** avant de changer de page. Le numéro de révision empêche d’écraser des modifications concurrentes.
5. Choisir **Simuler et joindre une capture**, exécuter le modèle et sélectionner le brouillon correspondant au TP. La capture est recalculée côté serveur à partir des paramètres affichés ; elle conserve les échantillons, indicateurs, paramètres, version, origine Web, statut synthétique et empreinte SHA-256. Aucun signal physique ni code étudiant exécuté.
6. Dans le carnet, consulter le graphique et les indicateurs de la pièce, télécharger son JSON ou retirer la pièce avant remise. Les images déjà jointes depuis Desktop sont téléchargeables ; l’envoi d’images depuis le Web n’est pas intégré.
7. Remplir les quatre rubriques, cocher la confirmation puis cliquer sur **Remettre le carnet**. Le carnet et ses pièces deviennent non modifiables. Le dépôt reçoit un horodatage UTC.
8. L’enseignant consulte et corrige le carnet dans Desktop, avec la note manuelle /20 et le retour pédagogique existants. L’étudiant consulte ensuite ces résultats depuis le Web.

Les carnets sont distincts des verdicts HIL et des données de recherche historiques. Aucun verdict matériel ni note automatique n’est produit. Les brouillons restent privés. Les pièces restent dans la base locale existante, sans service externe.
