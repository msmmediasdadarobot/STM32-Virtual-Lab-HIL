# Circuit RC et thermostat virtuels

## TP07R — Circuit RC

Circuit passe-bas du premier ordre (résistance de 10 kΩ en série, condensateur de 100 µF à la masse). La sortie est la tension aux bornes du condensateur. Le modèle est indépendant des cartes.

Équation : RC dUc/dt + Uc = Ue. Constante de temps τ = 1 s ; fréquence de coupure fc = 1/(2πτ) = 0,159 Hz. Le condensateur est initialement déchargé. La solution exacte à entrée constante est appliquée à chaque sous-pas au plus égal à 1 ms ; les formes variables sont approximées par leur valeur au milieu du sous-pas. Le modèle ADC idéal convertit Uc sur 12 bits, avec Vref = 3,3 V.

**Expérience de charge :** choisir TP07R, DC, 2,50 V, armer puis démarrer. La courbe RC_OUT atteint 1,580 V après 1 s, 2,376 V après 3 s et 2,483 V après 5 s. Abaisser la consigne à 0,20 V sans arrêter ; observer la décharge vers 0,20 V. La fenêtre Auto affiche les cinq dernières secondes au maximum ; exporter CSV pendant la manipulation pour conserver la capture. Les points RC_IN correspondent à la commande maintenue sur le sous-pas précédent.

**Expérience fréquentielle :** choisir Sinus, décalage 1,50 V, amplitude 1,00 V, fréquence 0,50 Hz. Après stabilisation, l'amplitude de sortie doit être proche de 0,303 V. Le générateur offre également carré, triangle et rampe.

## TP07T — Régulation thermique tout-ou-rien

Le modèle de plante utilise Cth dT/dt = P h − (T − Ta)/Rth, où h vaut 0 ou 1. Paramètres : résistance thermique 2 K/W, capacité 5 J/K, puissance virtuelle 25 W, constante de temps 10 s. La température initiale est égale à l'ambiance.

Le capteur idéal produit V = 3,3 T/100 (borné à 0–3,3 V). Le contrôleur de référence échantillonne la mesure toutes les 100 ms, la convertit en code ADC 12 bits et reconstruit la température. Il allume le chauffage si la mesure est inférieure ou égale à la consigne moins 0,5 °C, l'éteint si elle est supérieure ou égale à la consigne plus 0,5 °C et conserve son état entre les deux seuils. Le chauffage reste constant entre les décisions. La plante évolue par solution exponentielle exacte sur chaque intervalle de puissance constante.

**Expérience :** sélectionner TP07T, consigne 45 °C, ambiance 25 °C, puis armer et démarrer. Dans Thermostat, observer la montée de 25 °C à environ 45 °C après 5 s simulées puis les oscillations dues à l'hystérésis et au pas de commande. Abaisser l'ambiance à 20 °C en cours d'exécution : le contrôle maintient une température proche de la consigne. L'hystérésis correspond aux seuils de décision, pas à une garantie de confinement exact de la température réelle du modèle. L'onglet Analyseur logique montre HEATER et l'oscilloscope montre la tension capteur et la commande 0/3,3 V. L'export de l'onglet Thermostat inclut temps, consigne active, température, ambiance, tension capteur, état chauffage et code ADC aux instants d'avancement (historique borné à 4001 lignes).

**Limites :** chauffage seul, sans refroidissement actif ; si la consigne est inférieure à l'ambiance, aucune régulation vers une température plus basse n'est possible. Capteur et paramètres idéalisés, sans état thermique distribué ni retards parasites.

## Périmètre

TP07R et TP07T sont deux ateliers complémentaires au TP07, sans changement de numérotation des 16 TP contractuels. Les voies RC_IN, RC_OUT, THERM_SENSOR et HEATER sont uniquement logicielles ; aucun brochage physique n'est attribué et aucun code étudiant n'est exécuté par le simulateur. Aucun flashage HIL n'est nécessaire.
