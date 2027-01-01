# Diagnostic indépendant ADC et DAC — HIL seule

Firmware `firmware/HIL_L476RG/images/hil_analog_dc_v0.21.0.hex`. Aucun câble DUT, aucun montage externe alimenté. Retirer la boucle PA4–PA0 hors tension. Fermer l'application avant le diagnostic série.

## ADC1 / PA0
1. USB débranché, relier PA0 (CN7-28) à GND de la HIL via 1 kΩ. Rebrancher USB.
2. Exécuter :
   `python -m stm32_hil.analog_dc --port /dev/cu.usbmodem1203 --mode ground --isolated --report adc_ground.json`
3. Débrancher USB, déplacer uniquement l'extrémité GND de la résistance vers le 3,3 V de la même HIL (jamais 5 V). Rebrancher USB.
4. Exécuter :
   `python -m stm32_hil.analog_dc --port /dev/cu.usbmodem1203 --mode 3v3 --isolated --report adc_3v3.json`
5. Débrancher USB et retirer la résistance.

Critère : 1000 valeurs, timing conforme, toutes les valeurs à ±120 codes de 0 / 4095 selon le montage ; STOP confirmé. DAC désactivé pendant toute l'acquisition ADC.

## DAC1 / PA4
HIL seule, PA0 et PA4 non reliées à un autre signal. Multimètre en tension continue, câble noir COM sur GND, câble rouge V sur PA4 (CN7-32). Rebrancher USB.
```bash
python -m stm32_hil.analog_dc --port /dev/cu.usbmodem1203 --mode dac --isolated --report dac_dc.json
```
Lire la tension pendant les 8 secondes nominales ; 1,65 V nominal (critère de dépistage 1,5–1,8 V). Retour automatique à l'état inactif et STOP. Le logiciel ne prononce aucun PASS électrique pour le DAC ; la valeur lue au multimètre est indispensable. STOP peut interrompre la commande ; le délai firmware est indépendant du PC. Ce diagnostic n'est pas une calibration absolue.

Ne pas relier la DUT à ce stade. La recette locale PA4→PA0 reste disponible avec le firmware 0.21.0, après réussite des essais séparés.
