# Diagnostic DAC — HIL v0.8.0

## Conditions et principe
HIL NUCLEO-L476RG seule, raccordée par USB, sans DUT, shield ni câbles externes. DAC1 canal 1 en mode normal interne uniquement (DAC_MCR MODE1=011, buffer désactivé), raccordé sur silicium à ADC2_IN17. Aucune configuration de sortie PA4 ou autre broche de laboratoire. ADC2 calibré, 12 bits, HCLK/2 = 8 MHz nominal, échantillonnage 640,5 cycles. Chaque commande applique un code fixe, laisse le signal interne s'établir, effectue deux conversions ADC2 (première rejetée), puis désactive le DAC avant l'ACK. Les trois codes sont 1024, 2048 et 3072. SET arbitraire et ARM refusés, STOP désactive la sortie interne si nécessaire.

## Procédure
1. Exécuter git pull dans le dépôt local.
2. Programmer firmware/HIL_L476RG/images/hil_dac_v0.8.0.hex dans STM32CubeProgrammer avec vérification.
3. Fermer CubeProgrammer, réinitialiser la HIL, identifier le firmware, puis lancer le diagnostic :
```bash
python -m stm32_hil.diagnostics --port /dev/cu.usbmodem1203
python -m stm32_hil.diagnostics --port /dev/cu.usbmodem1203 --dac-test --isolated
```
4. Vérifier les trois codes DAC, les mesures ADC2 réelles, les différences en LSB, dac_disabled=true et STOP ACK. Critère de recette : 3/3, erreurs absolues ≤100 codes ADC (environ 2,44 % de pleine échelle), mesures croissantes, aucun défaut de communication et arrêt confirmé. Le résultat attendu est hil_dac_test_ok. Une erreur hors tolérance donne hil_dac_test_inconclusive.

Le DAC reste interne : aucune observation de LED ni aucun câblage n'est nécessaire. La qualification du signal sur une broche de sortie, avec une charge et un instrument de référence, relève d'une campagne différente. En cas d'erreur, conserver le journal, débrancher USB et ne pas raccorder la DUT.

Références : RM0351 Rev 10, §18.4.11 (DAC1 CH1 vers ADC2_IN17), §19.7 DAC_MCR MODE1=011, DS10198.
