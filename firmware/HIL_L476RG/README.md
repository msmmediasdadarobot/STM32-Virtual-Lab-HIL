# Noyau firmware HIL — intégration cible

Le cœur C11 comprend hil_protocol et hil_safe. Il traite les requêtes HELLO/CAPS, les trames invalides, les refus de commandes actives, STOP et le défaut de communication. L'interface d'isolation est injectable par callback.

## Test sur hôte
Depuis la racine : `sh scripts/test_firmware_host.sh`.

## Intégration STM32CubeIDE (après qualification du shield)
1. Créer un projet pour NUCLEO-L476RG / STM32L476RGT6.
2. Réserver USART2 PA2/PA3 pour VCP (115200 8N1), SWD PA13/PA14.
3. Importer Core/Inc et Core/Src du noyau portable.
4. Implémenter le callback matériel d'isolation conformément au schéma électrique qualifié ; garantir l'isolation dès la mise sous tension, avant toute initialisation logicielle.
5. Raccorder les fonctions de réception série et d'émission au noyau, fournir une base de temps monotone.
6. Construire avec la chaîne ARM, réaliser les tests en boucle locale sans DUT ni actionneurs, puis qualifier le shield.
7. L'activation des périphériques applicatifs nécessite une implémentation et une campagne de validation distinctes.

Ce noyau n'est pas un firmware flashable autonome. Aucun fichier .bin/.hex qualifié n'est livré.
