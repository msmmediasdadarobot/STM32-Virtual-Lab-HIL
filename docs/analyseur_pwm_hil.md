# Recette graphique PWM matérielle

Application PC 0.19.0, firmware 0.18.0-pwm-capture requis. Aucun reflash si déjà installé.

## Montage
HIL seule, DUT et autres signaux déconnectés. PA5 (CN10-11) relié à PA8 (CN10-23) de cette même carte par 1 à 4,7 kΩ. Effectuer toute modification hors tension.

## Utilisation
```bash
git pull
python -m stm32_hil.ui
```
Choisir **RÉEL — diagnostic**, sélectionner le port HIL, ouvrir **Mesure PWM matérielle — recette** puis confirmer le montage. Cliquer **Mesurer les 3 rapports cycliques** et attendre le STOP. Lire la période, le temps haut, la fréquence nominale, le rapport cyclique et le verdict. La représentation de deux périodes par ligne est reconstruite à partir d'une seule période mesurée. Ce n'est ni un oscilloscope ni une capture continue. Exporter le rapport JSON si nécessaire. Après recette, retirer la résistance hors tension.

Lancement direct :
```bash
python -m stm32_hil.pwm_monitor --port /dev/cu.usbmodem1203
```

Seuils : période 990–1010 ticks, écart rapport cyclique ≤1 point. STOP obligatoire. En cas de STOP non confirmé, débrancher la carte avant de vérifier le montage. Les fréquences/temps utilisent la base interne non étalonnée. Aucun verdict sur le code étudiant.
