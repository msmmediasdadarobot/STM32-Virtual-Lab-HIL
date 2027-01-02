# Contrôle qualité — application PC 0.42.0

## Périmètre
La capture de l'utilisateur confirme le suivi du rapport TP01 noté dans la version 0.41.0. La version 0.42.0 ajoute la récupération d'une fenêtre électrique du modèle ou du dernier scénario dans un brouillon explicitement lié, les graphiques, les indicateurs, les comparaisons descriptives applicables, les images et l'export de données.

## Contrôles effectués
- Compilation Python des modules et tests réussie.
- Suite ciblée : 138 tests comptabilisés, 130 réussis et 8 tests Qt ignorés (PySide6 indisponible).
- Test de capture pour les 16 TP, y compris les scénarios. Les données manquantes DMA restent nulles et la métrique de la voie incomplète n'est pas calculée.
- Migration SQLite additive ; conservation des carnets précédents. Contrôle de révision, profil, état brouillon, étudiant actif et cohérence groupe/session avant insertion ou suppression. Aucun enregistrement HIL créé.
- Conservation des extrema pour la représentation graphique ; précision du rapport cyclique limitée par l'échantillonnage. Exemple TP06 : environ 46 % pour une cible 45,45 % à 100 kHz.
- Essais graphiques ajoutés pour rapport avec image, PDF et capture automatique à l'arrêt ; non exécutés faute de PySide6/pytest. La suite complète n'est pas validée dans cet environnement.
- Firmware 0.31.0, protocole, accès série et protections du mode réel non modifiés.

## Recette locale
1. Créer une session TP06 et ouvrir un brouillon correspondant. Cliquer sur Ouvrir les instruments, vérifier le code du carnet lié.
2. Régler 0,5 V, armer, démarrer, attendre quelques secondes, arrêter ; répéter à 1,5 et 2,5 V.
3. Rouvrir le carnet lié, ouvrir Mesures / pièces ; vérifier les trois captures, leur contenu, l'aperçu et le CSV.
4. Ajouter une image PNG/JPEG, vérifier sa présence dans l'aperçu et le PDF.
5. Renseigner les quatre rubriques, remettre ; vérifier la consultation enseignant, l'impossibilité de supprimer ou ajouter des pièces et la persistance après redémarrage.
6. Vérifier un scénario TP14 nominal et en défaut ; contrôler le tableau et les graphiques. Vérifier qu'un changement de TP/mode délie le carnet et ne crée pas de capture parasite.

## Limites
Captures du modèle uniquement ; pas de qualification du programme étudiant ni de note automatique. Pas de capture historique intégrale, ni d'export des courbes mécaniques des ateliers complémentaires en dehors des 16 TP. Comparaison numérique limitée aux grandeurs directement comparables ; pour les autres TP, résultats du modèle et critères de référence. Les tableaux longs sont résumés à 20 lignes dans le PDF, complets en CSV. Pièces limitées aux captures et aux images PNG/JPEG normalisées. Le registre reste local et non authentifié. La preuve visuelle jointe n'est pas authentifiée.
