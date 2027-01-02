# Rapport de contrôle qualité — application PC 0.34.0

## Périmètre

Évaluation analogique TP07/TP08, campagnes synthétiques directes TP06/07/08/14, révision des tableaux PWM, détails par cycle, visualisation de transfert/comparaison. Les captures opérateur 0.33 montrent les quatre verdicts attendus et des valeurs tronquées. Le redimensionnement au contenu, les infobulles et les verdicts colorés visent à résoudre ce problème ; confirmation visuelle attendue.

## Contrôles exécutés

- 13 tests unitaires nouveaux : PASS. Incluent les huit démonstrations, les incertitudes, pertes, échantillons insuffisants, consignes absentes/dupliquées, bornes (comparaisons arrondies à 10⁻¹² V pour la stabilité numérique), saturation, estimation gain/offset et protection du fichier d'entrée.
- 10 tests PWM existants : PASS.
- 8 tests de recette universelle existants : PASS.
- Compilation syntaxique Python : PASS.
- Les quatre nouveaux fichiers d'exemple sont générés depuis les campagnes synthétiques déterministes.
- La suite intégrale et l'exécution Qt ne sont pas vérifiées dans cet environnement (dépendances Qt absentes). La recette macOS doit couvrir les huit démonstrations, la lisibilité des tableaux, les onglets, l'import des anciens exemples et l'export JSON.

## Décisions et limites

Critères de tension et consignes cohérents avec les profils existants (60 mV), dix échantillons minimum par consigne adoptés pour la recette. Quantification reconstruite à référence nominale 3,3 V et 4095 codes d'intervalle conformément au modèle du projet. La borne d'incertitude est appliquée à chaque erreur ; aucune hypothèse probabiliste ni division par racine du nombre de points. Gain, offset et proximité des rails sont des indicateurs descriptifs et non des preuves de cause matérielle. Les acquisitions analogiques réelles et les campagnes HIL–DUT automatiques restent à développer après qualification.

Aucune modification firmware, protocole série, autorisation de sortie ni câblage.
