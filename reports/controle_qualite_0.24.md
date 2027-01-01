# Rapport de contrôle qualité — Application PC 0.24.0

## Preuves et périmètre

La capture d'écran opérateur du 1 janvier 2027 confirme l'ouverture de l'espace instruments 0.23.0 sur macOS, le port ST-Link /dev/cu.usbmodem1303 visible et la mention non qualifié. La capture ne prouve pas un échange HELLO ni l'exécution de chacun des dialogues. Le firmware 0.22.0 est inchangé (SHA-256 HEX 482624a7e3ebd90b6b0c2c91b4fbcb2dff47895f3778e61bcaab866f0de638c4).

## Vérifications

- Composants de sortie fondés sur Snapshot ; les LED utilisent le dernier échantillon de la voie, et non la consigne seule. Les contrôles de simulation sont bloqués en mode réel.
- Synchronisation potentiomètre ↔ consigne numérique, poussoir momentané et affichage inactif à l'arrêt.
- Dix tests supplémentaires : huit profils actifs/inactifs, LED clignotante aux deux états, synchronisation et isolement du mode réel.
- 149 tests Python PASS ; 5 campagnes C PASS ; un avertissement de dépréciation d'une dépendance pytest.
- Rendu Qt hors écran, mode réel et simulation TP02/TP06 ; contrôle à 1280×800 et 940×650. Les cartes d'instruments ne s'étirent plus sur toute la hauteur.
- Échantillonnage de l'affichage simulé TP04–TP06 demandé à 100 kHz (plafond de 20 000 points conservé) pour réduire l'écart entre rapport théorique et estimation sur échantillons aux fenêtres courtes.

## Limites

Le moteur physique, les capteurs physiques paramétrables, les nouveaux TP et les stimuli réels configurables ne sont pas inclus. Le bouton et le potentiomètre ne modifient que le modèle de référence. La LED est un indicateur rafraîchi par l'interface (cadence 50 ms nominale), susceptible de ne pas représenter tous les fronts rapides ; les graphes restent la référence pour les chronogrammes. Les estimations sur échantillons peuvent s'écarter des consignes (fenêtre longue, aliasing, quantification temporelle). L'indicateur PWM n'affiche pas une vitesse ni un couple. Aucune nouvelle validation électrique HIL–DUT. Le rendu macOS de 0.24.0 reste à confirmer par l'opérateur.
