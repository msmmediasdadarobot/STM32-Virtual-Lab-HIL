# Analyseur logique réel D1

L'analyseur visualise les deux entrées PC7 (D1 du laboratoire) et PC13 (B1) de la HIL, avec l'horodatage de trame du microcontrôleur. Le firmware HIL reste 0.9.0-d1-input. La version PC 0.10.0 ajoute la capture graphique en lecture seule, sans activation de sortie.

## Mise en service
1. Conserver la HIL seule et le montage de pré-recette PC13–résistance 1 à 4,7 kΩ–PC7. Ne pas connecter la DUT.
2. Depuis la racine du dépôt local, environnement virtuel actif :
```bash
git pull
python -m pip install -e .
python -m stm32_hil.d1_monitor --port /dev/cu.usbmodem1203
```
3. Dans la fenêtre, vérifier le port de la HIL. Lancer Capturer (120 échantillons par défaut), maintenir puis relâcher B1 plusieurs fois.
4. Observer D1 en bleu et B1 en vert, les valeurs instantanées, le nombre de mesures et le verdict final. Exporter les données CSV ou le rapport JSON si nécessaire. Le bouton Annuler interrompt les requêtes à la fin du dialogue série en cours.
5. Dans l'application principale (`python -m stm32_hil.ui`), sélectionner RÉEL — diagnostic, choisir le port HIL, puis Analyseur réel D1.

## Interprétation
Les signaux constituent des lectures numériques réelles échantillonnées par requêtes HELLO/CAPS. Les segments en escalier ne déterminent pas l'instant exact des transitions. L'instrument n'est pas un oscilloscope analogique ni un analyseur haute fréquence. La comparaison D1/B1 vérifie la liaison résistive locale, pas une DUT. Le banc de laboratoire reste verrouillé ; aucun ARM, START ou SET n'est envoyé.
