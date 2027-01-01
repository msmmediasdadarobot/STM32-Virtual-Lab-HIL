# Mesure PWM par capture matérielle — HIL seule

## Architecture
TIM2 CH1 (PA5, AF1) génère une référence 1 kHz nominal à 25 %, 50 %, 75 %. TIM1 CH1/CH2 capture respectivement les fronts ascendants et descendants sur TI1 (PA8, AF1), compteur libre à 1 MHz nominal. Une période complète est calculée à partir de trois fronts consécutifs. Aucun canal laboratoire n'est armé. Sources ST : DS10198 Rev 11, tableau 17 ; UM1724 Rev 17, tableau 32 ; RM0351, TIM1/TIM8 (input capture), TIM2 et RCC.

## Montage et démarrage
DUT déconnectée, retirer toute liaison. Programmer la HIL seule avec vérification de l'image `firmware/HIL_L476RG/images/hil_pwm_capture_v0.18.0.hex`. Fermer CubeProgrammer, débrancher USB. Relier **PA5 CN10-11** à **PA8 CN10-23** de la même carte via 1 kΩ (1–4,7 kΩ admis). Aucun autre fil ni alimentation externe. Reconnecter USB. Depuis le dépôt, venv actif :
```bash
git pull
python -m stm32_hil.diagnostics --port /dev/cu.usbmodem1203
python -m stm32_hil.pwm_capture --port /dev/cu.usbmodem1203 --isolated --report hil_pwm_capture.json
```
Confirmer le firmware 0.18.0-pwm-capture avant le test. La commande produit trois brèves acquisitions locales (limite logicielle de 20 ms nominal par essai), puis STOP ; aucune activation continue. Au repos PA5 et PA8 sont en mode analogique (haute impédance), aucune liaison externe. En cas d’échec retirer USB avant de vérifier le câblage. Réinitialiser après défaut. Après essai retirer la résistance hors tension.

## Critères
Pour chaque point : période 990–1010 ticks ; rapport cyclique à ±1 point de la référence, 0 < durée haute < période, sortie relâchée, STOP confirmé. Ces critères vérifient le transfert local et l'accord entre timers utilisant la même base d'horloge, pas une mesure absolue étalonnée. Les fréquences et durées sont calculées à 1 MHz nominal. Aucun verdict programme étudiant. Le firmware 0.16.0 reste requis pour le graphique B1 tamponné ; la version 0.18.0 est dédiée à cette recette PWM CLI.
