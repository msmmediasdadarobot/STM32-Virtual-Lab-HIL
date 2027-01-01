# Rapport de contrôle qualité — Application PC 0.25.0

## Capture opérateur TP02
Analyse du CSV transmis : 20 000 lignes, toutes SIMULATION/TP02, données de 20,85 à 22,85 s, pas voisin de 100,005 µs. G1 et D1 valent 3,3 V sur chacun des points (0 discordance). Le suivi de l'état haut est conforme au modèle. Aucun front n'est présent ; la capture seule ne valide ni la durée de réponse, ni l'état bas, ni le fonctionnement DUT réel. Le VCP n'est pas sollicité par cette recette. Pour vérifier les transitions, actionner le bouton plusieurs fois dans les deux dernières secondes avant export, ou choisir une fenêtre de 3 s.

## Contrôles logiciel
- Générateur à cinq formes, amplitude, fréquence et rapport du carré réglables dans les limites définies.
- Écrêtage à 0,2–3,0 V, état d'écrêtage visible et DC indépendant de l'amplitude.
- Historique des réglages borné à 2000 événements, phase redémarrant lors d'un changement de configuration, pas de réécriture des segments précédents dans cet historique.
- Treize nouveaux cas automatisés (formes, rapport et fréquence, DC/écrêtage, préservation des segments, entrées invalides, interface et verrou réel).
- 162 tests Python PASS, un avertissement de dépréciation pytest ; cinq campagnes C PASS. Firmware 0.22.0 inchangé.
- Rendu Qt hors écran : carré réglable, indicateur ADC, panneau défilable à 940×650.

## Limites
La plage est celle du modèle de simulation, sans garantie de performance physique. Les fenêtres longues réduisent le nombre de points par période en raison du plafond de 20 000 points. La phase ne reste pas continue lors de modifications de réglages ; elle repart à zéro. Aucun stimulus général HIL réel ni modèle de moteur dynamique n'est livré. La recette macOS de 0.25.0 reste à vérifier. Le CSV opérateur n'est pas intégré au dépôt ; seuls les résultats agrégés sont consignés.
