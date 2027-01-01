# Rapport de contrôle qualité — L0/L1, MVP 0.1.0

**Date : 1 janvier 2027. Périmètre : développement logiciel et simulation, noyau C portable.**

## Résultats d'exécution

| Campagne | Résultat observé |
|---|---|
| pytest (Linux, Qt offscreen) | 26/26 réussis, 1,91 s |
| C11, compilateur hôte, -Wall -Wextra -Werror | Compilation réussie, exécution PASS |
| Application Qt | Parcours automatisé : armer, démarrer, consigne, sinus, contrôle, STOP, changement TP, diagnostic réel verrouillé |
| Tests de référence des TP | TP01 à TP08, 8 profils testés |
| Stockage et CSV | Test automatisé réussi |
| Protocole | CRC, COBS, tailles limites, trames segmentées et resynchronisation ; série simulée : identification, mauvais périphérique et délai |
| TP physiques et validation ARM | Non exécutés |

Commandes reproductibles depuis le dépôt : `python -m pytest -q` ; `sh scripts/test_firmware_host.sh`. Qt peut fonctionner sans écran avec QT_QPA_PLATFORM=offscreen. Les résultats sont des observations sur hôte, pas une qualification matérielle ni des résultats CI hébergés.

## Traçabilité fonctionnelle

| Exigence | Couverture de ce MVP |
|---|---|
| F01 | HELLO/CAPS avec transport simulé ; identité et version vérifiées, pas de DUT réel |
| F02 | 8 profils ; pas d'éditeur libre |
| F03 | Signaux synthétiques ; pas d'acquisition physique |
| F04 | Bouton, LED, générateur, commande PWM ; pas de dynamique moteur |
| F05 | Vérifications du modèle de référence uniquement ; pas d'oracle DUT fautif ni preuves de recette |
| F06 | CSV de la fenêtre et métadonnées SQLite ; rapport de session complet à développer |
| F07 | Non livré |
| F08 | Non livré |
| F09 | Cœur de refus de commandes actives, STOP et défaut à l'hôte ; pas de qualification électrique |

## Recette contractuelle

| ID | État |
|---|---|
| V01 | Non exécuté : continuité et shield |
| V02 | Partiel : logique d'inhibition testée à l'hôte ; reset, OE et perte réelle non testés |
| V03 | Partiel : commande active refusée ; contention et alimentation non testées |
| V04 | Non exécuté : aucune mesure analogique étalonnée |
| V05 | Non exécuté : aucune mesure temporelle sur oscilloscope |
| V06 | Hors périmètre : bus physiques |
| V07 | Partiel : corruption et resynchronisation ; gestion des doublons et stress à compléter |
| V08 | Hors périmètre : charge temps réel et gigue |
| V09 | Partiel logiciel : 8 modèles de référence ; 16 TP et DUT fautive restent à évaluer |
| V10 | Partiel : export et workflow Qt Linux offscreen ; dossiers d'installation Windows/macOS et relecture complète non qualifiés |

La fréquence TP04 et les réponses TP03 dans le simulateur ne constituent pas des captures de 100 périodes ni des mesures de latence EXTI sur STM32. L'estimation TP05 et les conversions TP07/TP08 sont idéalisées. L'horodatage virtuel n'est pas la mesure du temps réel. Aucun seuil de performance matérielle n'est déclaré acquis.

## Limites et suites

- L0 reste ouvert : schéma électrique complet du shield, protection, choix OE et revue indépendante de conception.
- L1 reste ouvert : projet CubeIDE, adaptation HAL, compilation et flash ARM, intégration GPIO/ADC/DAC/capture, recette V01–V05 sur deux cartes.
- Les entrées/sorties réelles sont volontairement verrouillées. Aucun binaire cible n'est produit.
- L'état de qualification du brochage est explicitement faux dans le manifeste ; ne pas raccorder le banc à partir de ce manifeste seul.
- Les TP supplémentaires et les modèles physiques avancés seront développés dans les lots suivants.
- Python/PySide6 sont le choix d'implémentation de bureau ; macOS et Windows nécessitent une qualification séparée.
- Le contrôle est distinct des documents de conception et du code, mais n'a pas été exécuté par un organisme tiers.

## Conclusion

MVP de simulation fonctionnel et tests logiciels réussis. L0/L1 contractuels ne peuvent être clôturés avant revue de conception matérielle et recette physique. Le cahier des charges et son rapport d'origine sont conservés sans modification.
