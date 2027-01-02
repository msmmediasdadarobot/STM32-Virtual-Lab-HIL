# Contrôle qualité — espace étudiant Web 0.47.0

## Périmètre
Ajout de vues HTML responsives rendues côté serveur, sans dépendance Web externe ni JavaScript. Les 16 fiches réutilisent le catalogue et les tâches pédagogiques du noyau partagé. Les données des séances et carnets proviennent des services existants. Aucune nouvelle base, aucun changement du schéma, de l’authentification, du firmware, de la métrologie, de l’étude historique ou du catalogue Desktop (y compris les ateliers supplémentaires).

## Vérification
Suite de non-régression logicielle Linux en mode Qt offscreen : **450 tests réussis, 93 sous-tests réussis, 1 test navigateur ignoré**, 1 avertissement tiers pytest/anyio. Le navigateur exécutable n’est pas disponible dans cet environnement ; la recette native Chrome/macOS et Windows reste nécessaire. Nouveau test HTTP avec registre synthétique : 16 fiches et liens, séances de son groupe uniquement, carnet personnel uniquement, note manuelle et retour, échappement HTML, route inconnue, accès sans session ou rôle inadéquat, mot de passe temporaire obligatoire, révocation après réinitialisation et absence de création du carnet par GET. Les tests existants POST, CSRF, origine, TLS et correction scientifique passent. Le test navigateur optionnel est enrichi avec les nouvelles étapes de navigation.

## Limites et suites
Consultation uniquement ; simulation Web, rédaction/remise Web, accès matériel distant et extension LAN/charge restent dans les lots ultérieurs. Notes et états sont ceux des carnets déjà enregistrés ; la version n’introduit aucune note automatique. Les fiches contiennent des références pédagogiques, non des résultats mesurés.

Aucune campagne métrologique ni pédagogique historique recommencée. Aucune nouvelle validation matérielle nécessaire pour la consultation Web ; maintenir les preuves et exigences de qualification des fonctions matérielles nouvelles. Les données de test sont synthétiques et non publiées comme résultats historiques.
