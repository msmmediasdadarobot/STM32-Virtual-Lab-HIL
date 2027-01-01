# TP02 — Bouton virtuel et LED virtuelle : recette bidirectionnelle

Le PC déclenche une impulsion fixe de 1,2 s sur G1 (HIL PC6), la DUT produit une réponse sur D1 (DUT PC7), l'application affiche les trois états réels avant, pendant et après. Il ne s'agit ni d'un bouton à maintien ni d'un contrôle automatique complet du code étudiant.

## Conditions matérielles impératives

Retirer hors tension la boucle locale HIL PC6–PC7. Vérifier le brochage de la révision des cartes, les niveaux 3,3 V, directions, absence de court-circuit et comportement lorsque l'une est hors tension. Disposer d'une interface de protection adaptée vérifiée sur chacune des deux voies (protection série et interfaces contre les conflits et l'alimentation parasite). Deux résistances seules ne constituent pas une qualification électrique. Ne pas relier 3V3/5 V des cartes ; alimentations USB propres. Ce tableau est la cartographie cible, pas une autorisation de câbler sans vérification.

| Fonction | HIL | Interface | DUT |
|---|---|---|---|
| G1 bouton | PC6 CN10-4 sortie temporisée | Protection voie G1 | PC6 CN10-4 entrée pull-down |
| D1 LED | PC7 CN10-19 entrée | Protection voie D1 | PC7 CN10-19 sortie |
| Masse | GND CN7-19 | référence commune vérifiée | GND CN7-19 |

Programme DUT : l'étudiant configure PC6 en entrée avec pull-down et PC7 en sortie, état initial bas. Il recopie l'état logique PC6 sur PC7. Aucun code DUT livré.

## Procédure après vérification électrique

HIL seule, programmer et vérifier firmware/HIL_L476RG/images/hil_tp02_pulse_v0.14.0.hex. Réinitialiser. Débrancher les deux cartes, réaliser uniquement le montage protégé validé, rebrancher. Sélectionner le port HIL après HELLO puis ouvrir le mode RÉEL, « Recette protégée TP02 ». Confirmer les protections seulement si vérifiées ; cliquer sur « Bouton virtuel — impulsion 1,2 s ». Une lecture avant, une pendant et une après est affichée. Résultat attendu 0 → 1 → 0, STOP confirmé. Exporter JSON. Ne pas utiliser la fenêtre si STOP ou identité incertains. En cas d'erreur, débrancher USB et contrôler. PC6 est haute impédance hors impulsion, le pull-down de la DUT définit l'état bas. La LED reflète uniquement la dernière lecture D1.

## Périmètre
Le firmware 0.14.0 n'est pas compatible avec la recette locale 0.13.0 ni l'analyseur D1 normal 0.9.0 ; ne pas permuter les images. Aucun mode ARM/START ni SET général. Les trois lectures ne prouvent pas une réponse continue ni une latence précise. 
