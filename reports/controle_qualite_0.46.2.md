# Contrôle qualité — portail local 0.46.2

## Anomalie
Une soumission du formulaire de changement de mot de passe produit une page HTTP 403 « Operation non autorisee ou invalide ». Ce message ne distingue pas un mot de passe actuel incorrect, un nouveau mot de passe identique ou une autre erreur de validation. La cause exacte sur le poste de l'opérateur n'est pas déterminée.

## Correction
Validation explicite des champs, confirmation du nouveau mot de passe, attributs d'autocomplétion dédiés, retour au formulaire avec message précis pour erreurs de saisie attendues (HTTP 400). Aucun secret n'est réinjecté dans le formulaire. Après succès, la session est révoquée et le portail revient à la connexion. Les contrôles d'origine, CSRF, identité, permissions et longueur du mot de passe sont conservés. Aucun changement de schéma, de données historiques, de firmware ni des TP.

## Tests
Tests ciblés de l'authentification, de la correction scientifique et du portail : 12 réussis, 1 test navigateur ignoré (navigateur exécutable non disponible), 1 avertissement tiers pytest/anyio. Premier lancement des tests Qt sans écran interrompu ; relance avec QT_QPA_PLATFORM=offscreen réussie. Données de test synthétiques. Cas vérifiés : mot de passe trop court, confirmation différente, mot de passe identique, ancien mot de passe incorrect, refus CSRF/origine, succès et reconnexion. Suite complète non relancée pour cette révision ciblée. Validation navigateur réelle sur macOS à effectuer.

## Recette opérateur
Redémarrer le portail après mise à jour. Ouvrir la racine, se connecter avec un compte actif. Saisir le mot de passe temporaire puis un nouveau mot de passe différent et sa confirmation. En cas de message de saisie, réessayer. Après succès se reconnecter avec le nouveau mot de passe. Aucune réinitialisation des comptes ni validation matérielle supplémentaire ne sont nécessaires.
