# TP06 — Moteur à courant continu virtuel

Le DUT de référence calcule un PWM de 1 kHz avec D = S1/3,3. Le modèle moteur reçoit la tension moyenne U = 12 D, et non le signal logique 3,3 V. Aucune carte ni alimentation moteur n'est requise en simulation.

## Modèle physique

Les équations en unités SI sont :

- L di/dt = U − R i − Ke ω.
- J dω/dt = Kt i − b ω − Cr.
- dθ/dt = ω ; vitesse (tr/min) = 60 ω/(2π).

| Paramètre | Valeur |
|---|---:|
| Tension alimentation virtuelle | 12 V |
| R | 2 Ω |
| L | 10 mH |
| Kt | 0,04 N·m/A |
| Ke | 0,04 V·s/rad |
| J | 2 × 10⁻⁴ kg·m² |
| b | 10⁻⁴ N·m·s/rad |
| Cr, couple résistant réglable | 0–30 mN·m |

Le moteur part du repos. L'intégration RK4 utilise des sous-pas au plus égaux à 1 ms et une commande moyenne au milieu de chaque sous-pas. Une butée idéale empêche la rotation négative : le couple résistant ne peut pas entraîner le moteur en sens inverse. Le courant peut devenir négatif lors d'une décélération (pont idéal). Il ne s'agit pas d'un modèle de commutation, de thermique, de saturation ou de protection électrique.

## Expérience

1. SIMULATION → TP06. Choisir DC, consigne 1,65 V, charge 0 mN·m.
2. Armer, démarrer, choisir l'onglet **Moteur DC**.
3. Attendre environ 3 s de temps simulé : 50 % de PWM, 6 V moyens, environ 1 273 tr/min et 0,333 A.
4. Passer à 20 mN·m sans arrêter : environ 1 061 tr/min et 0,778 A en régime établi, après le transitoire.
5. Modifier la consigne ou choisir Sinus 1 Hz, amplitude 0,5 V. Observer l'inertie mécanique.
6. Dans l'onglet moteur, CSV exporte les points de vitesse et courant en temps simulé (jusqu'à 4001 points, typiquement 20 éch./s). Les autres onglets exportent les signaux électriques. Exporter avant STOP, qui remet l'indication à l'état inactif.

La charge est un couple de freinage et non une masse. Les valeurs sont des paramètres pédagogiques, non des mesures d'un moteur identifié. L'horloge évolue par pas du logiciel et non par mesure d'une horloge physique. L'expérience ne valide pas un code étudiant ni une liaison HIL–DUT.
