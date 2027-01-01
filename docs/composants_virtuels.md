# Composants virtuels — Application PC 0.24.0

Dans l'espace SIMULATION, choisir un TP, cliquer sur Armer puis Démarrer. Les composants lisent les sorties du modèle de référence, indépendamment de tout port USB. Arrêter met l'affichage de sortie à l'état inactif.

| TP | Contrôle | Indicateur |
|---|---|---|
| TP01 | Fréquence de référence | LED D1 (niveau échantillonné) |
| TP02 | Interrupteur ou poussoir maintenu | LED D1 |
| TP03 | Interrupteur ou poussoir maintenu | Témoin impulsion P1 |
| TP04 | Fréquence de référence | Fréquence P1 |
| TP05 | Fréquence de stimulus | Estimation du modèle DUT |
| TP06 | Potentiomètre, formes préexistantes du générateur | Commande moteur PWM (rapport cyclique, pas vitesse) |
| TP07 | Potentiomètre, formes préexistantes du générateur | Code ADC 12 bits |
| TP08 | Consigne DAC virtuelle | Voltmètre A1 |

Le potentiomètre suit la consigne numérique et inversement. Le poussoir momentané applique 1 pendant son maintien et 0 à son relâchement ; l'interrupteur permet également de maintenir un état. La LED représente le dernier échantillon du signal logique, affiché à la cadence de rafraîchissement graphique. Les indicateurs numériques affichent les valeurs du modèle et non des mesures physiques.

Les signaux sur l'oscilloscope et l'analyseur logique restent des signaux simulés. Le choix du mode RÉEL ouvre l'espace des recettes de diagnostic sans exposer ces commandes virtuelles. Le programme réel de la DUT reste à la charge de l'étudiant.
