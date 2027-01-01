# Firmware diagnostic universel — 0.22.0

Une image pour les recettes L1 : B1 PC13, D1 PC7, LD2 PA5, PWM PA5, capture PWM PA8, acquisition tamponnée B1, oscilloscope analogique PA4–PA0 et diagnostic DC. Le TP02 protégé est également disponible sous ses conditions électriques propres. Les instruments se succèdent ; ils ne sont pas simultanés.

## Installation
Retirer hors tension toutes les liaisons, déconnecter la DUT, programmer et vérifier `firmware/HIL_L476RG/images/hil_universal_diag_v0.22.0.hex` sur la HIL seule. Réinitialiser puis fermer CubeProgrammer.
```bash
git pull
python -m stm32_hil.diagnostics --port /dev/cu.usbmodem1203
```
Attendu : `hil_diagnostic_ok`, firmware `0.22.0-universal-diag`, `qualified:false`, `physical_outputs:false`, `lab_outputs_enabled:false`, `channels:[]`. Les champs diagnostic annoncent les recettes disponibles ; ils ne sont pas une preuve de qualification électrique.

## Recette séquentielle sans reflash
Fermer les fenêtres de mesure avant une commande série. La DUT reste déconnectée. Un seul montage à la fois ; couper l'USB avant toute modification de câblage. Effectuer les étapes dans l'ordre et conserver les rapports.
1. Aucun fil : `python -m stm32_hil.diagnostics --port /dev/cu.usbmodem1203 --led-test --isolated` (trois impulsions LD2).
2. Aucun fil : `python -m stm32_hil.buffered_capture --port /dev/cu.usbmodem1203 --isolated --report universal_buffer.json` ; appuyer et relâcher B1 plusieurs fois durant les 12 s.
3. PA5 (CN10-11) → 1 kΩ → PA8 (CN10-23), HIL seule : `python -m stm32_hil.pwm_capture --port /dev/cu.usbmodem1203 --isolated --report universal_pwm.json`. Attendu : 3/3, fréquence 1 kHz nominale et STOP.
4. Retirer la liaison PWM. PA4 (CN7-32) → 1 kΩ → PA0 (CN7-28), HIL seule : `python -m stm32_hil.analog_scope --port /dev/cu.usbmodem1203 --isolated --report universal_analog.json`. Attendu : 1000 points, 10 Hz, plateaux 0,825/2,475 V nominaux, STOP.
5. Retirer la boucle analogique. Répéter l'étape 2 et vérifier l'identité firmware finale. Cette séquence éprouve la réutilisation de TIM2.

Alternative graphique : `python -m stm32_hil`, mode RÉEL diagnostic. Choisir les instruments de recette ; respecter les mêmes montages. Pour le diagnostic DC séparé, suivre `essai_analog_dc_hil.md` avec l'image universelle à la place de 0.21.0.

## Verrouillage
TIM2 est reconfiguré au début de chaque acquisition tamponnée, PWM ou oscilloscope. Une acquisition tamponnée active refuse les SET ; une sortie temporisée active refuse le démarrage du tampon. STOP interrompt les sorties temporisées et le tampon ; l'oscilloscope synchrone libère le DAC avant réponse (blocage borné à environ 1,1 s). Les commandes ARM/START/SET génériques restent interdites. Aucun montage HIL–DUT ne doit être utilisé durant cette recette locale. Le TP02 conserve la confirmation de protection externe vérifiée, sans autoriser un montage à deux résistances seul.

Les recettes VREFINT ADC1, DAC interne ADC2 et G1 en boucle locale restent sur leurs images dédiées (0.7.0, 0.8.0, 0.13.0). Les images précédentes restent disponibles.
