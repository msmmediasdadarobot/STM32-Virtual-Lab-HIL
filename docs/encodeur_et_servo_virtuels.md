# Encodeur incrémental et servomoteur virtuels

## TP06 — Encodeur A/B du moteur DC

L'onglet Encodeur A/B représente un capteur idéal solidaire de l'arbre du moteur DC. Il délivre deux signaux logiques virtuels 0/3,3 V, déphasés d'un quart de période, avec 20 cycles par tour et par voie. La séquence directe est 00 → 10 → 11 → 01 → 00. Le compteur x4 donne 80 coups par tour et est calculé à partir de la position angulaire cumulée, sans perte d'impulsions simulée.

La fréquence instantanée de référence est f = 20 n / 60, avec n en tr/min. L'acquisition graphique reconstruit les niveaux à partir de l'interpolation linéaire des angles intégrés du moteur, dans les 20 dernières ms, avec un pas nominal de 10 µs. La fréquence affichée est celle du modèle, non une mesure sur une entrée physique. L'export CSV dans cet onglet contient ENC_A et ENC_B.

**Expérience** : sélectionner TP06, DC 1,65 V, charge 0 mN·m ; armer et démarrer ; ouvrir Encodeur A/B. Après stabilisation, la fréquence est proche de 424,41 Hz. Avec une charge de 20 mN·m, elle devient proche de 353,68 Hz. Observer le déphasage et l'évolution du compteur, exporter avant d'arrêter.

## TP06S — Atelier complémentaire PWM servomoteur

Le DUT de référence produit une impulsion positive par période de 20 ms. La consigne angulaire (0–180°) fixe sa largeur par w = 1 ms + θc/180 × 1 ms. La valeur est retenue au début de chaque trame PWM. Le servomoteur démarre à 90°. Son modèle de position est :

dθ/dt = saturation((θc − θ)/τ, −vmax, +vmax),

avec τ = 0,12 s et vmax = 300°/s. La solution par morceaux pour chaque consigne constante est intégrée analytiquement. Aucune dynamique électrique, charge, jeu mécanique ou mesure physique n'est modélisée.

| Consigne | Largeur d'impulsion | Fréquence |
|---|---:|---:|
| 0° | 1,000 ms | 50 Hz |
| 90° | 1,500 ms | 50 Hz |
| 150° | 1,833 ms | 50 Hz |
| 180° | 2,000 ms | 50 Hz |

**Expérience** : sélectionner TP06S, armer et démarrer à 90°, ouvrir Servomoteur puis passer à 150°. Observer la montée progressive de l'angle et l'indicateur angulaire. Dans Oscilloscope, choisir 100 ms pour afficher plusieurs trames. CSV dans Servomoteur exporte les consignes et positions aux instants de l'avancement logiciel (historique borné à 4001 lignes). Les transitions de consigne dans cette courbe sont représentées à cette cadence, non au pas de la trame PWM.

## Périmètre

Les deux expériences sont exclusivement simulées. Le TP06S est un atelier complémentaire de TP06 ; il ne modifie pas la numérotation des 16 TP contractuels. Aucun brochage ni câble HIL–DUT n'est requis ou validé pour ces nouveaux modèles. Il n'existe pas encore de liaison entre ces signaux virtuels et un étudiant exécutant son programme sur la DUT réelle.
