# Espace instruments — Application PC 0.23.0

Firmware universel compatible : 0.22.0-universal-diag. Le mode simulation et le mode réel diagnostic possèdent des espaces de travail distincts.

## Démarrage

Depuis le dépôt, environnement virtuel actif :

```bash
git pull --ff-only
python -m stm32_hil
```

Choisir RÉEL — diagnostic, actualiser les ports puis sélectionner la HIL. Un seul ST-Link détecté peut être présélectionné ; en présence de plusieurs cartes, sélectionner explicitement la HIL, puis cliquer sur Identifier HIL (HELLO). Si un port précédemment sélectionné disparaît, sélectionner de nouveau le port correct. Le port identifié est refermé après HELLO ; chaque instrument établit sa propre liaison et applique ses contrôles de compatibilité.

## Instruments

| Instrument | Montage de recette |
|---|---|
| Analyseur D1 | PC7, B1 en boucle locale résistive ou observation DUT via interface protégée vérifiée (lecture seule) |
| Analyseur tamponné B1 | HIL seule, aucun câble externe, 12 s à 1 kHz nominal |
| Fréquencemètre PWM | HIL seule, D13/PA5 vers D7/PA8 via 1–4,7 kΩ |
| Oscilloscope analogique | HIL seule, A2/PA4 vers A0/PA0 via 1–4,7 kΩ |
| Recette TP02 | Deux voies protégées vérifiées, conditions de la recette TP02 dédiée |
| Analyse JSON hors ligne | Aucun accès au port |

Utiliser un seul instrument à la fois. Fermer l'instrument avant d'en ouvrir un autre. Couper les alimentations avant toute modification des liaisons. Ne pas réaliser une interconnexion HIL–DUT avec deux résistances seules en tant qu'interface qualifiée. Le firmware de diagnostic refuse les commandes générales d'armement et de stimulation.

En cas de CAPTURE_FAILED suivi de BAD_STATE, arrêter l'essai, contrôler le montage hors tension, puis réinitialiser la HIL. STOP est une commande d'arrêt, pas une levée de défaut. L'état interne SAFE/FAULT n'est pas exposé dans CAPS par le firmware 0.22.0.

Les TP simulés restent accessibles en sélectionnant SIMULATION. Le programme de la DUT est réalisé séparément par l'étudiant.
