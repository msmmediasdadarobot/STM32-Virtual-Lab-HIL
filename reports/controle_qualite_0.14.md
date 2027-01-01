# Rapport de contrôle qualité — TP02 v0.14.0

| Contrôle | Résultat |
|---|---|
| Recette physique G1 0.13 | PASS 3/3, STOP confirmé, selon journal opérateur |
| Tests Python Qt offscreen | 91/91 réussis, avertissement pytest de dépendance |
| Tests C hôte | 3 campagnes PASS |
| Compilation cible Cortex-M4 | Reproductible, HEX checksum et vecteurs validés |
| Séquence TP02 simulée | 0 → 1 → 0 ; ACK et STOP, retour incorrect non conforme |
| Verrou interface | Confirmation obligatoire, impulsion unique par action, pas de commande continue |
| Recette électrique bidirectionnelle | En attente de protection vérifiée et essai physique |

## Limites
Test logiciel avec transport fictif ; image non testée sur carte. Timeout logiciel sans watchdog matériel indépendant. Le statut conforme concerne trois lectures et non l'ensemble du code étudiant. La LED représente la dernière lecture et non un flux continu. Le bouton est désactivé durant l'impulsion ; la fermeture normale de la fenêtre attend le retour du worker. STOP tenté en fin de transaction. En cas d'arrêt non confirmé débrancher la HIL. Qualification électrique externe nécessaire ; ne pas effectuer de liaison intercartes sans interface vérifiée. Le firmware 0.13 de recette locale reste disponible, 0.9 pour observation D1. Aucun code DUT livré. Contrôle de développement distinct, non certification tierce.
