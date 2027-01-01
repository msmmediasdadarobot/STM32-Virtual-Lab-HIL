# Recette locale G1 — HIL seule

## Objectif
Vérifier la sortie PC6 (G1) avec une boucle physique vers PC7 (D1). Le firmware 0.13.0-g1-loopback est un diagnostic isolé réservé à cette recette, non un firmware de TP actif.

## Montage
Débrancher les deux USB, retirer toutes les liaisons entre les cartes, ainsi que la boucle PC13 éventuelle. Laisser la DUT déconnectée. Sur la HIL seule, relier PC6 (CN10-4) à PC7 (CN10-19) avec la résistance série 1 kΩ. Vérifier qu'aucune autre liaison n'existe. PC7 est une entrée à pull-down interne dans cette image. PC6 est en mode analogique haute impédance hors impulsion. Aucun signal 5 V ni alimentation externe.

## Téléversement et essai
Depuis le dépôt local, git pull. Avec STM32CubeProgrammer, programmer et vérifier firmware/HIL_L476RG/images/hil_g1_loopback_v0.13.0.hex dans la HIL seule. Réinitialiser, fermer STM32CubeProgrammer, vérifier le port puis exécuter :
```bash
python -m stm32_hil.diagnostics --port /dev/cu.usbmodem1203
python -m stm32_hil.diagnostics --port /dev/cu.usbmodem1203 --g1-test --isolated --report hil_g1.json
```
Adapter le port si nécessaire. La commande accepte uniquement une identité firmware conforme et un état initial inactif, émet trois impulsions de 1,2 s, vérifie la lecture haute sur PC6 et PC7, attend la libération automatique, vérifie PC6 désactivée/PC7 basse et demande STOP. Résultat attendu : hil_g1_test_ok, 3/3, auto_released true, stop_ack true. En cas d'erreur, débrancher USB, contrôler le montage, ne pas recommencer à l'aveugle. Retirer la boucle hors tension après le test. Ne pas connecter la DUT avec cette image ; l'analyseur D1 normal nécessite le firmware 0.9.0.
