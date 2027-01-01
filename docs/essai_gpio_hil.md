# Essai GPIO d'entrée de la HIL — version 0.4.0

## Objectif
Vérifier la lecture d'une entrée GPIO réelle par la HIL et sa transmission à l'application PC : bouton intégré B1 (PC13). Aucune DUT, aucun shield, aucun fil externe et aucune sortie de laboratoire ne sont requis. Les signaux de labo restent désactivés.

Référence : STMicroelectronics UM1724, NUCLEO-L476RG, bouton B1 relié à PC13 par SB17 ; RM0351, GPIO MODER/PUPDR/IDR. L'image configure PC13 en entrée, sans pull interne ; elle lit le niveau logique brut. La polarité de la pression est déterminée expérimentalement, sans supposition.

## Téléversement et essai
1. Laisser uniquement la HIL connectée via ST-LINK USB.
2. Ouvrir STM32CubeProgrammer, sélectionner `firmware/HIL_L476RG/images/hil_gpio_input_v0.4.0.hex` et programmer avec vérification. Cette opération remplace le firmware de diagnostic précédent ; son HEX reste disponible pour retour arrière.
3. Déconnecter STM32CubeProgrammer puis appuyer sur RESET.
4. Dans le Terminal, depuis le dépôt avec le venv actif, lancer :
```bash
git pull
python -m stm32_hil.diagnostics --port /dev/cu.usbmodem1203 --button --repeat 120 --report hil_gpio.json
```
5. Pendant la campagne, appuyer sur le bouton utilisateur bleu B1 (pas RESET), maintenir au moins une seconde, relâcher au moins une seconde, répéter. Ne pas relier les broches à un autre dispositif.

Le port est un exemple ; utiliser le port de la HIL visible sur le poste. Le diagnostic transmet uniquement des trames HELLO, avec le contenu JSON `{"diagnostic":"gpio_input"}`. La réponse CAPS expose le niveau brut 0/1 dans gpio_raw et indique diagnostic_gpio=PC13. Une requête HELLO standard reste stable et ne contient pas la mesure dynamique. Le champ physical_outputs=false reste impératif.

## Critère
- 120 échanges valides, séquences continues, aucun défaut de trame détecté ; firmware v0.4.0-gpio-input.
- Deux transitions au minimum entre niveaux stables, chaque niveau stable étant corroboré par au moins trois échantillons consécutifs.
- PASS lorsque ces conditions sont satisfaites ; INCONCLUSIF si l'opérateur ne produit pas les transitions attendues ; erreur si perte de protocole ou absence d'extension.

L'échantillonnage est piloté par PC et non représentatif d'une capture GPIO rapide/DMA. Le résultat vérifie la chaîne en lecture seule. Aucun résultat de sortie GPIO, DAC, ADC ou PWM n'en est déduit.

## Construction
```bash
HIL_GPIO_INPUT=1 sh scripts/build_hil_diagnostic.sh
```
Le script utilise Zig 0.15.2 ; le fichier produit s'appelle hil_diagnostic.hex dans le répertoire build/diagnostic. L'image v0.4.0 publiée a été construite avec ce drapeau. L'ancien fichier de diagnostic v0.3.0 reste accessible dans images/ ; pour le reconstruire à l'identique, utiliser le commit 9477cbaaa6cb4accb31d45694e2f3b2f26c6bb36.
