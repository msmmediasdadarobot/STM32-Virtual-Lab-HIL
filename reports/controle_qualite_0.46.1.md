# Contrôle qualité — portail local 0.46.1

## Anomalie observée
Un compte étudiant actif avec changement de mot de passe obligatoire reçoit un HTTP 403 générique après soumission du formulaire dans Chrome. Le filtre vérifie strictement Host et Origin. La politique antérieure no-referrer peut rendre l'origine du POST de navigation opaque (null), ce qui explique le symptôme ; confirmation sur le poste utilisateur encore nécessaire.

## Modification
Politique Referrer-Policy: same-origin : référence limitée à la même origine, compatible avec les soumissions natives. Contrôles Host/Origin exacts, CSRF authentifié, cookies, rôles et changement obligatoire conservés. Aucun changement de la base de données, des données scientifiques historiques, du matériel, du firmware ni des 16 TP.

## Vérification
Suite complète : 449 tests réussis, 93 sous-tests réussis, 1 test navigateur ignoré (Chromium inexécutable dans cet environnement). Un avertissement de dépréciation externe pytest/anyio. Tests HTTP sur données synthétiques : politique de référent, refus de null/absence/origine étrangère, compte étudiant temporaire, changement du mot de passe, refus de l'ancien mot de passe, reconnexion et isolation des rôles ; contrôle TLS conservé. Test navigateur ajouté, à lancer avec Playwright et CHROMIUM_EXECUTABLE pointant vers un navigateur installé. Aucun nouvel essai matériel requis pour ce correctif logiciel.

## Recette sur macOS
Mettre à jour la branche, réinstaller le paquet éditable, arrêter puis relancer le portail et ouvrir http://127.0.0.1:8766/ dans un nouvel onglet. Se connecter avec un compte étudiant actif et son mot de passe temporaire, effectuer le changement puis se reconnecter. Vérifier les séances et carnets personnels, puis se déconnecter. Ne pas envoyer de mot de passe ni de données individuelles au dépôt.
