# Rapport de contrôle qualité — PC 0.27.0

## Recette opérateur 0.26.0
La capture macOS du TP06 indique 1,65 V, PWM 50 %, vitesse initiale graphiquement proche de 1 273 tr/min puis 1 061,03 tr/min et courant 0,778 A sous 20 mN·m. Valeurs d'équilibre analytique : 1273,24 puis 1061,03 tr/min ; courant en charge 0,77778 A. Recette visuelle de simulation conforme, sans vérification externe du temps ou du courant réel.

## Contrôles 0.27.0
- Encodeur direct : séquence Gray, 80 coups/tour en x4, fréquence et rapport sur échantillons, changement de charge, historique borné, export CSV, arrêt.
- Servo : convergence analytique, vitesse bornée, PWM aux trois angles de référence, mise à jour à la trame suivante, export et arrêt.
- 183 tests Python PASS (11 de plus dont deux cas issus de l'extension du catalogue) ; un avertissement de dépréciation pytest dépendance. Cinq campagnes C PASS, firmware inchangé.
- Rendu Qt hors écran 1280×800 (encodeur et servo) et 940×650 (servo) : courbes, indicateur d'angle, états, défilement. La dernière entrée du catalogue nécessite le défilement sur petite fenêtre.
- Fréquence affichée en charge : 353,68 Hz. Position à 150° : 150,00°, impulsion 1,833 ms.
- Aucun accès série nouveau, aucune modification du firmware ni du protocole.

## Limites et choix
20 cycles/tour, modèle servo avec plage 1–2 ms et dynamique idéale : paramètres de démonstration non identifiés sur un équipement réel. L'encodeur reconstruit les niveaux à partir de l'angle interpolé entre sous-pas moteur ; compteur idéal, sans erreurs de capteur, sans marche arrière. Les courbes servo utilisent les instants d'avancement, la consigne tracée n'est donc pas horodatée à l'échelle de la trame. Pas de rétroaction vers DUT réelle. TP06S est un atelier supplémentaire, sans affecter les identifiants contractuels TP09–TP16. La recette macOS 0.27.0 et la qualification électrique restent à réaliser.
