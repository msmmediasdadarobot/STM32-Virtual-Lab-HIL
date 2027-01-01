# Diagnostic ADC — HIL v0.7.0

## Conditions
HIL NUCLEO-L476RG seule, raccordée par USB. Aucun fil, DUT, shield ou source externe. L'image diagnostic n'active aucune sortie de laboratoire (ni GPIO de sortie, ni PWM, ni DAC).

## Principe
ADC1_IN0 mesure VREFINT, référence interne du STM32. La conversion en 12 bits donne le code N. La valeur individuelle de calibration C est lue dans la mémoire système (0x1FFF75AA, étalonnage usine à VREF+=3,0 V). Estimation de VREF+ en mV : 3000 × C/N. Sur la NUCLEO alimentée par USB, une valeur proche de 3300 mV est attendue. L'ADC est auto-calibré, en mode single-ended, horloge HCLK/2 nominale 8 MHz, acquisition 640,5 cycles. Les temporisations d'initialisation et les attentes de statut sont bornées. Des erreurs ADC sont signalées sans activer de sortie. VREFINT n'est pas une mesure instrumentée indépendante.

## Procédure
1. Exécuter git pull dans le dépôt local.
2. Programmer firmware/HIL_L476RG/images/hil_adc_v0.7.0.hex dans CubeProgrammer avec vérification.
3. Fermer CubeProgrammer, réinitialiser la carte. Vérifier HELLO/CAPS avec la première commande, puis effectuer la campagne de 20 échantillons :
```bash
python -m stm32_hil.diagnostics --port /dev/cu.usbmodem1203
python -m stm32_hil.diagnostics --port /dev/cu.usbmodem1203 --adc-test --repeat 20
```
4. Attendre le rapport hil_adc_test_ok et le verdict PASS. Critères diagnostiques : 20 conversions reçues, calibration constante et plausible, VREF+ estimée entre 2800 et 3600 mV, étendue maximale de 50 mV. Ces seuils sont des critères de recette de développement, pas les spécifications de précision du silicium.

Si le port ne répond pas, réinitialiser la HIL et recommencer le diagnostic simple. En cas de adc_error ou résultat inconclusif, conserver le rapport et ne pas connecter la DUT.

Références : RM0351 §18.4.6–18.4.12, §18.4.34, §18.7.2 ; DS10198 tableaux 9, 26 et 76.
