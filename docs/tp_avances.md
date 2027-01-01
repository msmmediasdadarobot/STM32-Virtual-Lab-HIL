# TP13–TP16 — Expériences avancées en simulation

Application PC 0.30.0 ; firmware HIL 0.22.0 inchangé. Les scénarios s'exécutent avec une DUT de référence modélisée. Aucun signal matériel n'est émis.

## Utilisation

Sélectionner SIMULATION, choisir le TP, armer puis démarrer. Régler le stimulus et cliquer sur Exécuter le scénario. Consulter Résultats, les chronogrammes ou la courbe PID. Relancer après activation du défaut. Le bouton Tester modèle exécute la recette prédéfinie. Exporter les résultats au format CSV (pour le PID, tableau toutes les secondes ; onglet oscilloscope : échantillons toutes les 100 ms).

| TP | Réglage | Critère de recette | Défaut |
|---|---|---|---|
| 13 | Distance 10, 50, 100 cm | erreur ≤ max(2 cm, 5 % de la consigne) | absence d'écho (timeout 30 ms) |
| 14 | Angle 0, 90, 180° | 20 ms ±1 ms ; impulsions 1/1,5/2 ms ±50 µs | impulsion 2,5 ms rejetée |
| 15 | Consigne 50 °C, départ 25 °C | erreur à 60 s ≤2 °C ; dépassement ≤10 °C | chauffage virtuel désactivé |
| 16 | Intervalle événement 37 ms (réglable 30–100 ms) | périodes 10/100 ms ±5 % ; 100 événements avec réponse ≤20 ms | surcharge du 51e événement |

## Modèles

- Ultrason : vitesse conventionnelle 343 m/s ; durée de vol aller-retour 2d/c ; trigger 10 µs, attente de 200 µs et écho échantillonné à 1 µs ; timeout sans écho. La DUT de référence reconstruit la distance à partir des points du créneau.
- Servo : 3 périodes de 20 ms, impulsion 1 à 2 ms, conversion linéaire 0–180°. Le TP14 décode l'angle commandé ; la dynamique mécanique est illustrée séparément par l'atelier TP06S.
- PID : plante C=5 J/K, R=2 K/W, puissance maximale 25 W, ambiance 25 °C. Équation C dT/dt = Pmax·u − (T−Ta)/R. Commande PID discrète à 100 ms (Kp=0,10 K⁻¹, Ki=0,015 K⁻¹s⁻¹, Kd=0,01 s/K), dérivée sur la mesure, anti-windup conditionnel et saturation 0–100 %. ADC idéal 12 bits sur 0–100 °C. L'oscilloscope représente la tension du capteur et une tension moyenne équivalente au rapport PWM, pas des impulsions PWM. Le graphique PID présente les températures en °C.
- Ordonnancement : modèle préemptif à priorité fixe, pas 1 ms, tâches périodiques 10 ms (1 ms de calcul), 100 ms (3 ms de calcul) et événement (2 ms). Priorité 10 ms > événement > 100 ms. La réponse D1 est émise à la fin du calcul de l'événement. Les périodes sont évaluées à partir des instants de premier service ; les 100 événements sont tous vérifiés, la trace présente une fenêtre de 200 ms. La surcharge porte le calcul du 51e événement à 25 ms.

## Domaine de fonctionnement

Les valeurs et résultats sont simulés. Aucun noyau FreeRTOS, firmware étudiant ou périphérique physique n'est exécuté. Le TP13 n'émet aucun rapport U1 matériel ; les voies électriques de tous ces TP restent non qualifiées et verrouillées.
