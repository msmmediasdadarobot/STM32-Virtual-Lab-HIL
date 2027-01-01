# Rapport de contrôle qualité — HIL v0.6.0 PWM

Date : 1 janvier 2027.

| Contrôle | Résultat |
|---|---|
| Recette v0.5.0 sur HIL réelle (journal opérateur) | 3/3 ACK, PA5 IDR=1, auto-release déclaré, STOP ACK, aucune erreur ; observation visuelle à confirmer |
| Tests ciblés Python (protocole, série, diagnostics, LED, PWM) | 31/31 |
| Tests C hôte | 3 campagnes PASS, dont expiration PWM et refus de commande hors liste |
| Compilation Cortex-M4 Zig 0.15.2 | PASS |
| HEX | 5724 octets flash ; checksum, vecteurs et adresses contrôlés |
| Reproductibilité HEX | Deux builds identiques |
| Émulation Unicorn, MMIO simulés | PASS : TIM2 PSC/ARR/CCR1, CEN, CC1E, PA5 AF1, 25/50/75 %, STOP, refus ARM |
| PWM matériel | Essai réel à effectuer |
| Suite graphique complète | Non réexécutée pour cette livraison |

SHA256 HEX : 27e6bd0c40616d7e28a4c3d83db065f7342aca153ba78355c5d2cb928c2a6062.
SHA256 binaire : adf45644f116b59ee7c3656f39c36d6f730095a1247cef9d4869cf438e76d4c3.

## Limites et conditions de validité
- La fréquence de 1 kHz et les rapports cycliques sont nominaux : aucun signal physique n'a été mesuré. registers_ok vérifie PSC, ARR, CCR1, CC1E et CEN. L'émulation n'émule pas la forme d'onde électrique.
- L'expiration de 1200 ms est logicielle, non protégée par un watchdog indépendant. auto_released est déduit de CAPS, non d'une mesure d'impédance. HIL seule impérative.
- Le SET diagnostic n'est jamais rejoué automatiquement par le client ; le protocole diagnostic ne garantit pas l'idempotence des doublons retardés.
- Aucun canal de laboratoire, firmware universel qualifié, code DUT, ADC/DAC réel ou raccordement HIL-DUT n'est livré par ce jalon.
- Contrôle de développement distinct, pas certification par organisme tiers.

## Recette physique — 1 janvier 2027
Le journal opérateur confirme 0.6.0-pwm, hil_pwm_test_ok, 3/3 rapports cycliques (25, 50, 75 %), registers_ok=true et auto_released=true pour chacun, stop_ack=true, error=null, hello_attempts=1. L'opérateur indique une variation de la LED sur la HIL. La mesure électrique de fréquence, de rapport cyclique et de durée reste à réaliser. Deux tentatives initiales ont échoué avant SET (aucune réponse HELLO, 0/3) ; après un diagnostic simple réussi, la campagne active est passée. La cause exacte du timeout initial n'est pas établie. En cas de récidive, vérifier le port, le démarrage du firmware et exécuter d'abord le diagnostic simple.
