# Rapport de contrôle qualité — PC 0.28.0

## Recette opérateur 0.27.0

- Encodeur TP06 : capture macOS, vitesse 1273,24 tr/min, 20 cycles/tr, fréquence affichée 424,41 Hz, compteur x4 33150. Les traces montrent A en avance sur B d'environ un quart de période ; fréquence cohérente avec n×20/60 = 424,413 Hz. L'évolution du compteur n'est pas vérifiable à partir d'une seule capture.
- Servo TP06S : capture macOS, consigne et position 48,24°, largeur 1,268 ms (théorie 1+48,24/180 = 1,268 ms), fréquence 50 Hz et suivi visuel sur plusieurs variations de consigne. Recette visuelle simulation conforme ; aucune preuve d'acquisition réelle.

## Contrôles 0.28.0

- 198 tests Python PASS (15 cas supplémentaires, dont 4 cas issus des catalogues de profils et de composants), un avertissement de dépréciation pytest dépendance. Cinq campagnes C PASS, firmware inchangé.
- RC : solution exponentielle à τ, charge/décharge, fidélité du passé, code ADC, atténuation du sinus, export et arrêt.
- Thermostat : montée initiale analytique, invariance du partitionnement à 50 et 100 ms pour une consigne constante, commutations, réponse à une variation d'ambiance, export et contrôles d'état.
- Interface Qt hors écran 1280×800 (RC et thermique), 940×650 (thermique). Catalogue défilable sur petite fenêtre ; contrôles réels restent verrouillés.
- Observations écran hors écran : charge RC à 2,45 V à 4 s ; thermostat avec ambiance abaissée à 20 °C, température 44,66 °C et commande ON à l'instant capturé.

## Limites et choix

Paramètres RC et thermiques choisis pour enseignement, non identifiés expérimentalement. Générateur RC approximé au milieu des sous-pas ; la tension d'entrée exportée est la valeur appliquée durant le sous-pas précédent. Les courbes thermiques et CSV représentent les instants d'avancement logiciel (habituellement 50 ms) et non des captures métrologiques ; une transition intermédiaire peut n'apparaître qu'au point suivant. Seuils d'hystérésis sur la mesure ADC et possibles dépassements entre échantillons. Chauffage sans refroidissement. Aucune liaison ou boucle réelle HIL–DUT ouverte. La recette macOS de 0.28.0 demeure à effectuer.
