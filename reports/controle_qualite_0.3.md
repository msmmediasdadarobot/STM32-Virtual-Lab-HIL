# Rapport de contrôle qualité — livraison 0.3.0
Date : 1 janvier 2027.

## Résultats d'exécution

| Campagne | Résultat observé |
|---|---|
| Python, Linux, Qt offscreen | 42/42 tests réussis (2,07 s) |
| Tests C sur hôte | 3 campagnes PASS (diagnostic, machine d'états, UART HAL fictif) |
| Compilation croisée Zig 0.15.2 / Clang | ARM ELF32, Cortex-M4, ARMv7E-M Thumb-2, ABI soft-float |
| ELF | Point d'entrée Thumb 0x080001E5 ; vecteurs à 0x08000000 ; BSS 3228 octets dans SRAM1 |
| Intel HEX | 3044 octets de données flash ; contrôle checksum, plages, vecteurs PASS |
| Reproductibilité | Deux compilations dans répertoires distincts, fichiers HEX identiques |
| Unicorn 2.1.4 | Exécution du code machine avec MMIO simulée : HELLO/CAPS, refus ARM, STOP ACK ; écritures GPIOA limitées aux registres de PA2/PA3 |
| USB réel | Aucun périphérique VCP disponible depuis l'environnement Linux distant ; aucun flash ni échange sur carte effectué |

Image : firmware/HIL_L476RG/images/hil_diagnostic_v0.3.0.hex
SHA256 du fichier HEX : f630076b69bc23f68d67c5c23c7717ece1f1a4e7ea162f3906c8416affeea527
SHA256 de la représentation binaire : 2bc788cdb114e30b3b270a411efba366e699dbc5d9963a5ae965964c573a4872

## Contrôle et limites

- L'image est autonome (startup, script linker, USART2, protocole C), sans dépendance CubeIDE/HAL. Le choix bare-metal est limité au diagnostic afin de fournir un HEX immédiatement testable ; le firmware universel actif doit encore être intégré et qualifié.
- Les registres du diagnostic sont fondés sur RM0351, DS10198 et UM1724 ; les étapes de programmation suivent UM2237. L'émulateur utilise des registres simulés, non un modèle exhaustif du silicium : il ne démontre pas le comportement électrique, les horloges réelles, la gigue, les interruptions SysTick réelles ou l'absence de pertes sur carte.
- Le callback d'isolation est sans action physique dans l'image diagnostic : aucun OE n'est configuré. La HIL doit rester seule, sans shield/DUT, pendant le premier essai. Ne pas utiliser cette image pour activer le banc.
- L'inventaire USB ne lit pas le code DUT et ne flashe aucune mémoire. Le probe est volontairement limité à HELLO ; l'identité CAPS déclarée n'est pas authentifiée. Le VCP ST-LINK peut être visible même si le firmware n'est pas installé.
- V01–V05 restent non qualifiés physiquement. Le firmware HIL actif, le shield, la calibration, DMA et les captures sont à réaliser ou à vérifier. Les deux fichiers Word contractuels sont conservés.
- La machine de commande HIL v0.2 reste exclusivement active sur fixture ; aucune sortie réelle n'a été ajoutée.
- Le rapport est distinct de la documentation, produit par le développeur et non un tiers indépendant.

## Recette locale suivante

Téléverser uniquement sur la HIL isolée, vérifier via STM32CubeProgrammer et produire le rapport JSON avec le diagnostic PC. Vérifier identité, version 0.3.0-diagnostic, protocol 1, qualified=false, physical_outputs=false. Ne pas considérer cette recette comme une qualification du shield.
