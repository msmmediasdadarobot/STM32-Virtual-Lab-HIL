# Rapport de contrôle qualité — Diagnostic G1 v0.13.0

| Contrôle | Résultat |
|---|---|
| Mesures D1 v0.12 sur macOS | Confirmées par capture opérateur |
| Suite Python Qt offscreen | 87/87 réussis |
| Tests C hôte | 3 campagnes PASS |
| Build Cortex-M4 | Réussi, binaire reproductible, contrôle checksum Intel HEX et vecteurs |
| Hôte G1 | Identité exacte, état inactif requis, 3 impulsions, STOP, refus sans confirmation explicite |
| Noyau C | Durée fixe 1200 ms, expiration, STOP, refus hors état, faute matérielle |
| Recette électrique G1 | À réaliser sur HIL seule avec résistance |
| Liaison bidirectionnelle DUT | Non qualifiée, non activée |

## Limites

L'image n'a pas été testée physiquement ni émulée au niveau registres. Le timeout logiciel ne remplace pas une sécurité matérielle indépendante. Une vérification par IDR ne constitue pas une mesure analogique. PC7 utilise un pull-down interne dans cette image diagnostique. Le contrôle de la désactivation est effectué après temporisation et non en continu. Aucun code DUT, aucun TP actif ni commande de sortie persistante. Retirer la DUT avant téléversement et essai. Conserver la version firmware 0.9.0 pour observation DUT habituelle. Rapport de développement distinct, non certification tierce.
