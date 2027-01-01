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

## Observation indépendante de la DUT (PC 0.11.0)

Le sélecteur de mode propose « DUT — observation seule (interface protégée vérifiée) ». L'instrument affiche uniquement D1 (PC7), indépendamment de B1. Le bouton Capturer est verrouillé tant que l'opérateur n'a pas confirmé l'interface protégée vérifiée. Cette confirmation ne constitue pas une mesure électrique ni une qualification automatique.

Avant tout raccordement, appliquer les [conditions de préparation](preparation_dut_d1.md). Tant qu'elles ne sont pas remplies, laisser la DUT déconnectée et utiliser uniquement la pré-recette HIL.

Une capture complète produit le statut OBSERVATION, les échantillons, le temps relatif et le nombre de transitions stables, sans verdict de conformité du programme étudiant. Le CSV contient time_hil_us, relative_s, d1_pc7 ; le JSON identifie le mode dut_observation. La cadence série ne permet pas de mesurer précisément les fronts rapides. Aucun stimulus ni commande ARM/START/SET n'est envoyé.

## Mesures numériques (PC 0.12.0)

Après une capture DUT complète, la ligne de mesures affiche la période, la fréquence, le rapport cyclique, le nombre de cycles complets et la cadence effective. Le JSON inclut digital_metrics. Chaque transition observée est estimée au milieu de l'intervalle entre deux échantillons de niveaux différents. Les cycles partiels aux extrémités sont exclus des calculs de période et de rapport cyclique. Sans deux fronts montants observés, les valeurs de période, fréquence et rapport cyclique sont indisponibles. La borne de période moyenne est conditionnelle à l'absence de fronts non détectés et ne comprend pas l'erreur de base de temps. Les niveaux 0 et 1 sont logiques : aucune tension électrique n'est mesurée. Aucun verdict étudiant automatique.
