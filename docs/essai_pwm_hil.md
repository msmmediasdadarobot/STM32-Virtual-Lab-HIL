# Essai PWM matériel TIM2 — HIL v0.6.0

## Conditions
**HIL NUCLEO-L476RG seule, alimentée par USB. Débrancher la DUT, tout shield et tous les fils externes avant la programmation et l'essai.** LD2/PA5 est aussi exposée sur D13/CN10-11. Ne jamais utiliser ce diagnostic avec une autre carte raccordée.

## Configuration
TIM2_CH1, PA5 AF1, PWM mode 1 actif haut. HSI16 nominal, APB1 sans division. PSC=15, ARR=999 ; fréquence nominale 1000 Hz, CCR1=250, 500, 750 (25, 50, 75 %). Une commande active dure 1200 ms nominalement ; l'expiration logicielle et STOP désactivent le timer et placent PA5 en mode analogique sans pull. Le firmware refuse ARM et les commandes de laboratoire.

## Procédure
1. Depuis le dépôt local et la branche feature/l0-l1-mvp, exécuter git pull.
2. Dans STM32CubeProgrammer, programmer firmware/HIL_L476RG/images/hil_pwm_v0.6.0.hex avec vérification. Déconnecter CubeProgrammer et réinitialiser la HIL.
3. Dans le terminal, environnement Python activé :
```bash
python -m stm32_hil.diagnostics --port /dev/cu.usbmodem1203
python -m stm32_hil.diagnostics --port /dev/cu.usbmodem1203 --pwm-test --isolated
```
4. Observer LD2 : trois niveaux de luminosité croissants, séparés par des phases d'extinction. Vérifier que LD2 reste éteinte à la fin.
5. Le résultat attendu est hil_pwm_test_ok, completed=3, registers_ok=true pour les trois rapports cycliques, auto_released=true, stop_ack=true, error=null.

En cas d'échec, de LED restant allumée ou de comportement inattendu, débrancher l'USB et ne pas raccorder la DUT. Le retour à l'état inactif est une déclaration logicielle, pas une mesure électrique. Seule une mesure instrumentée ultérieure pourra qualifier la fréquence, le rapport cyclique et la durée.

Références : ST DS10198 (table des fonctions alternatives PA5 TIM2_CH1 AF1), RM0351 (TIM2, RCC, GPIO), UM1724 (NUCLEO-L476RG, LD2).
