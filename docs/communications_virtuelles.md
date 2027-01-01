# TP09–TP12 — Acquisition et communications en simulation

Application PC 0.29.0. Les expériences utilisent un DUT de référence modélisé et ne nécessitent aucune carte. Le firmware diagnostic HIL 0.22.0 reste inchangé.

## Utilisation

1. Lancer `python -m stm32_hil` dans l'environnement virtuel du dépôt.
2. Choisir SIMULATION, puis un TP09 à TP12.
3. Armer, démarrer, régler les paramètres, puis cliquer sur **Exécuter le scénario**.
4. Consulter Transactions et les chronogrammes dans Oscilloscope ou Analyseur logique (selon le TP).
5. Activer le défaut proposé, relancer le scénario et comparer les résultats.
6. Exporter le CSV depuis Transactions pour obtenir les enregistrements ou depuis l'onglet graphique pour obtenir la trace ; arrêter le banc.

| TP | Paramètres | Critères du modèle | Défaut injecté |
|---|---|---|---|
| TP09 DMA | S1 0,50 V, S2 2,50 V (deux valeurs distinctes entre 0,2 et 3 V) | 100 blocs de 32 paires ADC, zéro perte, erreur ≤ 60 mV | bloc 50 absent |
| TP10 UART | premier octet 85 (0x55), compteur modulo 256 | 1000 octets exactement identiques, 115200 bauds, 8N1, LSB d'abord | bit inversé à l'index 500 |
| TP11 I²C | température −40 à 125 °C | adresse 7 bits 0x48, registre 0x00, lecture signée sur 16 bits, MSB d'abord, centièmes de °C | NACK à l'adresse |
| TP12 SPI | octet 165 (0xA5), adresse 42 (0x2A) | mode 0, MSB d'abord, écriture 02 2A A5 puis lecture 03 2A 00, résultat A5 | lecture à l'adresse suivante |

Le bouton Tester modèle lance les vérifications nominales et de défaut, dont trois températures pour l'I²C. La transaction I²C se termine normalement par un NACK du maître après le dernier octet.

## Domaine de validité

- DMA : reconstruction mathématique de codes ADC 12 bits, blocs de 32 paires à cadence conventionnelle 1 kHz ; pas d'exécution DMA ni de retour U1 physique.
- UART : trames idéales alignées TX/RX (sans latence de réponse) ; l'analyse graphique montre quatre octets, le tableau compare les 1000.
- I²C : chronogramme idéal à 100 kHz nominal, sans modélisation des résistances de tirage, du temps de montée ni de l'arbitrage. Les octets et ACK sont construits par le modèle.
- SPI : mémoire volatile de 256 octets, horloge idéale 1 MHz nominale, remise à zéro lors d'une nouvelle configuration. Les niveaux MISO durant les commandes sont des valeurs conventionnelles, non des mesures.
- Aucun programme étudiant n'est exécuté ou validé par ces scénarios. Les verdicts concernent exclusivement les modèles logiciels.
- Les bus matériels et les voies de stimulation HIL–DUT réservées à ces TP restent verrouillés jusqu'à qualification.
