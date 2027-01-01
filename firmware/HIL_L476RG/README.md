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

## Contrôleur et adaptateur 0.2

- `hil_controller` : machine d'états et callbacks de qualification/configuration/stimuli/isolation. Démonstration uniquement via fixture hôte ; le code refuse de qualifier tout adaptateur non fixture.
- `Target/hil_uart_adapter.[ch]` : adaptation HAL diagnostic sur USART2, avec RX bornée, extension de HAL_GetTick au-delà du wrap 32 bits et traitement d'erreur. Le noyau `hil_safe` reste utilisé ; il n'active aucune sortie.
- `tests/fake_hal` : en-tête de test hôte, à exclure impérativement du projet cible.

Pour CubeIDE, importer uniquement les sources Core et Target nécessaires, utiliser le vrai HAL généré pour STM32L476RG, initialiser USART2 et appeler `hil_uart_adapter_init(&adapter, &huart2, isolate_callback, context)` après mise en sécurité initiale matérielle. Vérifier son retour ; appeler `hil_uart_adapter_poll(&adapter)` dans la boucle principale de diagnostic. Le callback d'isolation est obligatoire et doit être implémenté pour le shield qualifié. Ne pas importer les fixtures hôtes dans le projet cible. Pas de fichier .ioc ni binaire cible validé ; aucun mode actif physique.

## Image de diagnostic autonome 0.3.0

Le dossier Diagnostic fournit une implémentation bare-metal indépendante du HAL, strictement réservée à la mise au point VCP. L'ELF ARM Cortex-M4 est compilé avec Zig/Clang, le HEX est publié dans images/. Le projet CubeIDE/HAL actif reste distinct. Voir [premier essai HIL](../../docs/premier_essai_hil.md). Ne pas connecter les signaux DUT ou le shield à cette image.
