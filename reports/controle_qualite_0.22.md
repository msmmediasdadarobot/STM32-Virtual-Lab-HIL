# Contrôle qualité — consolidation diagnostic universel 0.22.0

## Périmètre
Une nouvelle image réunit B1/D1, LD2, PWM PA5 et capture PA8, tampon B1, oscilloscope PA4–PA0 et DC ADC/DAC, plus TP02 à impulsion protégée. Versions antérieures conservées. ADC VREFINT, DAC interne ADC2 et boucle G1 locale restent des images séparées pour éviter les reconfigurations ADC et distinguer les recettes G1. Pas de firmware universel actif définitif, pas de fonctionnement simultané des instruments.

## Vérification
- 137 tests Python réussis (130 précédents + 7 compatibilités universelles simulées). Un avertissement pytest de dépendance.
- C : 5 suites hôte réussies. Nouvelles assertions : identité CAPS, refus de SET pendant tampon, refus de démarrage tampon pendant DAC actif, arrêt et nouvelle acquisition, PWM après DAC, refus après FAULT, ARM refusé. Vérification de la présence des callbacks avant activation de l'identité universelle.
- Deux compilations ARM Cortex-M4 avec Zig 0.17.1, HEX identiques ; binaire 15 964 octets, BSS 69 324 octets sur 96 KiB SRAM réservée par le linker ; assertion de réserve minimale de pile 8 KiB respectée. SHA-256 HEX : 482624a7e3ebd90b6b0c2c91b4fbcb2dff47895f3778e61bcaab866f0de638c4.
- La base TIM2 est reconfigurée à chaque démarrage de recette ; le tampon interdit les opérations SET et inversement. STOP annule le tampon en cours. L'acquisition analogique synchrone conserve sa durée bornée et ne traite pas STOP pendant la capture ; le DAC est désactivé avant transfert.
- Mesures DUT opérateur : PC7 à 0 V pour PC6 bas et 3,27 V pour PC6 haut, sans HIL. Cela confirme seulement les deux états statiques du programme de référence.
- Recette physique de 0.22.0 encore à effectuer : aucun de ces nouveaux tests n'a été réalisé sur la nouvelle image physique dans cet environnement. Les tests des anciennes images ne se substituent pas à la recette séquentielle. Les confirmations de protection TP02 restent obligatoires ; pas de qualification HIL–DUT.
