# Préparation de la première liaison DUT–HIL : observation numérique

## Conditions préalables

- Deux cartes NUCLEO-L476RG identifiées, HIL avec firmware 0.9.0-d1-input, DUT avec programme écrit et chargé par l'étudiant.
- Signal lent de sortie DUT prévu sur PC7 (D1 du laboratoire, CN10-19 selon cartographie de conception), niveaux logiques compatibles 3,3 V. Vérifier le brochage sur la révision exacte des cartes avant câblage.
- Disposer d'un multimètre et d'une interface de protection dimensionnée ; contrôler les niveaux du signal DUT, la masse, les directions des broches, les courts-circuits et le comportement lorsque l'une des cartes n'est pas alimentée.
- Retirer le montage local B1/PC13–PC7 de la HIL avant toute future liaison DUT.
- La liaison de signal devra être protégée, uniquement DUT vers HIL (PC7 en entrée), avec référence de masse commune contrôlée. Ne pas relier les rails 3,3 V ou 5 V entre les cartes. Chaque carte peut être alimentée séparément par son USB ST-LINK, sous réserve de vérification du montage.
- Une résistance de 1 kΩ seule ne qualifie pas une interface, notamment contre les surtensions, les conflits de sorties et l'alimentation parasite. Ne pas effectuer la liaison sans protection vérifiée.

## Recette après validation électrique

Identifier le port HIL par HELLO/CAPS et vérifier que les sorties de laboratoire restent désactivées. Ouvrir l'analyseur réel D1, choisir le mode d'observation DUT et confirmer la protection uniquement si elle a été vérifiée. Capturer un signal lent ; vérifier la présence des états attendus, conserver le CSV et le JSON. Aucun verdict automatique sur le programme DUT n'est produit à cette étape. Aucune programmation de la DUT par l'application.
