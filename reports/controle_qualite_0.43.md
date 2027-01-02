# Contrôle qualité — 0.43.0

## Recalcul effectué le 2 janvier 2027

Sources analysées : articles 1 et 2, NucleoLab_Etude_Complete.docx, NucleoLab_Mesures_metrologiques.xlsx.

- Métrologie : 34 comparaisons ; fréquence 3 (0,152 %), rapport cyclique 6 (0,4443 %), tension DC 4 (0,400 %), amplitude 7 (0,480 %), période 7 (0,100 %), impulsion 7 (0,400 %). Aucune erreur relative observée > 0,5 %. Aucune ligne ne contient de lien de preuve ; cinq mesures du rapport cyclique sans identifiant instrument. Champs de campagne incomplets ; qualification globale INDETERMINATE.
- Étude pédagogique : le texte contient « données générées informatiquement », « données fictives » et précise que le générateur introduit volontairement un effet favorable. Cette contradiction avec le statut réel annoncé doit être résolue par l'auteur ; les calculs sont étiquetés synthétiques, et non résultats d'efficacité.
- Post-test : +6,408 points [2,105 ; 10,711], p=0,004905 ; rétention +11,341 [6,617 ; 16,065], p=0,00003259 ; arbitrage +6,235 [2,046 ; 10,423], p=0,004920 ; interaction −0,255 par point de prétest, p=0,09848. Correspondance aux résultats arrondis du document.
- ICC(A,1) 0,8610 ; IC bootstrap [0,4758 ; 0,9732] avec graine explicite, proche mais non identique à l'IC du document. Kappa 0,6667 (matrice agrégée figure 8) ; 15/18 accords exacts ; IC du kappa non reproductible sans scores B individuels.
- Pilote : 63,875/100, 48,25 min, 6/8 succès et 6/8 clarté ; I-CVI diagnostic 0,6667, S-CVI/Ave 0,9333. Le nouveau calcul ne prouve pas que le pilote ni la revue d'experts ont effectivement eu lieu.
- Version historique non établie ; le classeur contient des indications non normalisées dans la colonne de précision, insuffisantes pour lier la campagne à une version exacte.
- Les deux articles sont des documents de conception/protocole ; ils ne démontrent pas que la version actuelle était utilisée lors de la campagne historique.
- Le prompt maître et les fichiers distincts de matrice/feuille de route n'ont pas été retrouvés sous ces noms dans les arbres main et feature/l0-l1-mvp. Le cahier des charges, les articles et PROJECT_STATUS.md servent de référentiel ; les nouvelles pages complètent l'existant, sans l'écraser.

## Limites de livraison

Le registre contient uniquement des agrégats ; restauration des données d'étude génériques, gestion complète des correcteurs et lancement multi-utilisateur LAN restent à implémenter. Interface Qt à recetter sur poste réel ; aucune nouvelle mesure ni mise à jour du firmware. Le serveur loopback n'est pas un service LAN et ne constitue pas une frontière de sécurité contre le propriétaire du système. 

Tests exécutés : 4 tests unitaires scientifiques PASS ; import complet des deux sources PASS ; génération CSV/JSON/HTML PASS ; compilation syntaxique PASS ; requêtes Web loopback index/rapport 200, sans clé 403. La suite intégrale précédente et la recette Qt n'ont pas été exécutées dans cet environnement (PySide6 et pytest indisponibles).
