# Oscilloscope analogique — recette locale

## Configuration
HIL seule, DUT totalement déconnectée. L'image 0.20.0-analog-scope utilise DAC1_OUT1 (PA4) comme stimulus local et ADC1_IN5 (PA0) comme entrée. DAC externe bufferisé, ADC 12 bits auto-calibré. TIM2 à 1 MHz nominal ; 1 000 conversions espacées nominalement de 1 ms, 10 périodes nominales à 10 Hz (alternance des codes DAC 1024 et 3072, 50 points par demi-période). Timestamps au lancement de conversion, DAC désactivé avant transfert par 10 pages. Acquisition logicielle bornée, non DMA.

## Montage
USB débranché, retirer la liaison précédente PA5–PA8. Programmer la HIL seule et vérifier l'image `firmware/HIL_L476RG/images/hil_analog_scope_v0.20.0.hex` ; fermer CubeProgrammer et débrancher USB. Relier PA4 (CN7-32) à PA0 (CN7-28) **sur la même carte** via 1 kΩ (1–4,7 kΩ admis). Aucun autre câble de signal, aucune alimentation externe. Reconnecter USB.

## Test
```bash
git pull
python -m stm32_hil.diagnostics --port /dev/cu.usbmodem1203
python -m stm32_hil.analog_scope --port /dev/cu.usbmodem1203 --isolated --report hil_analog_scope.json --csv hil_analog_scope.csv
```
Confirmer le firmware 0.20.0-analog-scope avant d'exécuter. Attendre STOP. Puis ouvrir l'application PC 0.20.1, mode RÉEL diagnostic, **Oscilloscope analogique — recette**, confirmer le montage et cliquer **Capturer 1 s**. Alternative :
```bash
python -m stm32_hil.analog_monitor --port /dev/cu.usbmodem1203
```
Ne pas modifier le montage en cours d'essai. En cas de défaut débrancher USB avant toute vérification. Retirer la résistance hors tension après recette.

## Critères
1 000 échantillons et dix pages consécutives sans erreur, timing 900–1 100 µs, moyenne 990–1 010 µs, plateaux ±120 codes hors 3 premiers points de chaque demi-période, 10 fronts montants/9 descendants au seuil 2048, fréquence nominale 9,9–10,1 Hz, sortie DAC relâchée et STOP confirmé. Tensions converties nominalement par 3,3 V × code/4095. Aucune calibration absolue. Affichage réel des points acquis, interpolation linéaire indicative. Pas de mesure de fronts rapides ou entrée DUT à ce stade. Les autres diagnostics nécessitent leurs images dédiées précédentes.

Références : ST DS10198 Rev 11 tableau 16 (PA0 ADC12_IN5, PA4 DAC1_OUT1) ; UM1724 Rev 17 tableau 32 ; RM0351 GPIO ASCR, ADC, DAC, TIM2.

## Diagnostic des valeurs incohérentes
En cas de FAIL à 50 ou 60 Hz et près des rails, une entrée flottante est possible ; vérifier hors tension le repérage de CN7 (PA4 broche 32, PA0 broche 28, PA1 broche 30 entre elles), la continuité de la liaison, la résistance et les contacts. Ne pas conclure sans contrôle : un problème de sortie DAC est aussi possible. Le Vpp affiché en PC 0.20.1 est le max moins le min des échantillons ; les médianes des phases DAC bas/haut sont séparées. Le firmware 0.20.0 est inchangé.
