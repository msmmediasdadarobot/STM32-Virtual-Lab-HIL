# Pré-recette D1 — entrée numérique PC7 de la HIL

## Objet
Contrôler l'entrée D1 prévue pour la lecture d'une commande d'actionneur venant ultérieurement de la DUT. D1 est le nom du canal de laboratoire ; sur NUCLEO-L476RG, PC7 correspond à CN10-19 et à Arduino D9 (CN5-2), **pas** à Arduino D1. Le bouton B1 est sur PC13 (CN7-23). Vérification documentaire : ST UM1724 Rev 17, tableaux 23 et 32. Les deux entrées sont lues simultanément dans GPIOC_IDR ; PC7 et PC13 configurées en entrée sans pull interne. Le firmware ne pilote aucune sortie laboratoire ; ARM et SET refusés.

## Matériel
HIL NUCLEO-L476RG, câble USB, deux fils de prototypage, résistance série 4,7 kΩ (1 à 4,7 kΩ acceptable). Pas de DUT, ni shield, ni alimentation externe. Ce test local ne remplace pas le shield protégé ni sa qualification électrique.

## Procédure
1. HIL seule, sans câblage. Exécuter git pull puis programmer firmware/HIL_L476RG/images/hil_d1_v0.9.0.hex dans STM32CubeProgrammer avec vérification. Fermer le programmeur, réinitialiser et vérifier le firmware par le diagnostic simple.
2. Débrancher l'USB. Identifier par les repères de broches et la documentation CN7-23 (PC13) et CN10-19 (PC7). Relier uniquement ces deux broches par la résistance série. Ne pas relier les broches 3V3, 5V, SWD ou Arduino D1. En cas de doute, arrêter.
3. Rebrancher la HIL. Dans le terminal, lancer :
```bash
python -m stm32_hil.diagnostics --port /dev/cu.usbmodem1203
python -m stm32_hil.diagnostics --port /dev/cu.usbmodem1203 --d1-test --repeat 120 --report hil_d1.json
```
4. Pendant environ 10 secondes, appuyer sur le bouton bleu B1 pendant une seconde puis relâcher une seconde ; répéter 3 à 4 fois. Les deux entrées doivent basculer ensemble. Après l'essai, débrancher USB puis retirer la liaison.
5. Résultat attendu : hil_d1_preflight_ok ; 120/120, au moins 2 transitions stables sur chacune des deux entrées, accord ≥95 %. Un niveau fixe ou un désaccord donne INCONCLUSIF.

## Suite de recette
L'étape suivante nécessite l'identification des deux cartes, vérification électrique de la voie protégée D1 (3,3 V, masse commune, protection série et absence de contention), et un signal logique lent produit par le programme de l'étudiant sur PC7 de la DUT. Aucune programmation de la DUT n'est effectuée par la plateforme. Ne pas connecter la DUT tant que la protection et les deux directions ne sont pas vérifiées. D1 ne doit pas être confondu avec PA2/USART2 (Arduino D1).
