# Qualification des interfaces HIL–DUT

Les TP simulés utilisent des DUT de référence modélisées. En HIL réel, la DUT
exécute uniquement le programme externe de l'étudiant. Les essais de boucle locale et
les diagnostics de firmware ne constituent pas une qualification de liaison.

| Étape | Critère |
|---|---|
| Inventaire | Révisions des deux cartes et schémas officiels, affectations des broches et sens de chaque voie confirmés |
| Interface protégée | Protection électrique adaptée par voie, maîtrise des conflits de direction, surtensions et alimentation partielle ; deux résistances seules ne suffisent pas |
| Alimentations | Référence de masse commune documentée ; aucun pont entre rails 3,3 V ou 5 V des deux cartes alimentées séparément |
| Contrôle passif | Continuité, absence de court-circuit et vérification hors tension avant branchement |
| Mesures locales | Niveaux et repos contrôlés, acquisition et désactivation observées |
| Qualification par voie | Contrôle de l'interface par méthode et critères documentés, incluant démarrage, reset, défaut et carte non alimentée |
| Recette dédiée | TP02 protégé seulement après qualification des deux voies, sans commande générale |
| Extension | Qualification indépendante des voies analogiques, PWM et communications avant autorisation de leurs TP réels |

Conserver les sorties générales verrouillées tant que la qualification n'est pas établie.
