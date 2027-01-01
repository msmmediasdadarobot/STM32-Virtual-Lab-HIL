# Rapport de contrôle qualité — HIL v0.4.0, GPIO d'entrée

Date : 1 janvier 2027.

## Résultats observés
| Contrôle | Résultat |
|---|---|
| Recette USB réelle v0.3.0 | 100/100, sans erreur, preuve opérateur (PV séparé) |
| Python Linux / Qt offscreen | 48/48 tests réussis (1,86 s) |
| Noyaux C hôte | 3 campagnes PASS |
| Compilation ARM Cortex-M4 | Zig 0.15.2, ELF et HEX produits |
| Intégrité HEX | 3492 octets flash, contrôle adresse/vecteur/checksum PASS |
| Reproductibilité | HEX identiques sur deux constructions |
| Émulation Unicorn | PC13 simulé 0/1/0 lu par le code machine, aucune configuration GPIO de sortie, ARM NACK, STOP ACK |
| Extension PC | Échantillons bruts, contrôle de séquence et de stabilité, test de firmware absent |
| Essai GPIO PC13 réel | À exécuter sur HIL seule |

SHA256 du HEX : 922f4fc16756bdb77985398ad8c8ecd1df070662aac0abf733c27e153e8bdc13.
SHA256 du binaire : b5922de2eb1377e695e8abeb4b1e440382968978ae599b60b27ea94956009efc.

## Limites et suites
- Le GPIO du bouton PC13 est un diagnostic isolé de la HIL, et non une voie de laboratoire. Aucun pin du shield n'est activé ; l'interface USB existante est conservée. Le code DUT reste exclusivement à la charge de l'étudiant.
- Les registres GPIOC sont testés sous MMIO simulée, non sur silicium. La connexion B1-PC13 dépend de la configuration matérielle documentée (UM1724 SB17). Le test en lecture seule observe des niveaux bruts et n'impose pas une polarité ni un délai de rebond.
- La nouvelle image bare-metal est une étape intermédiaire avant le firmware universel. Les entrées et sorties de laboratoire, ADC, DAC, PWM, capture, DMA, protections du shield et qualification réelle ne sont pas livrées. Aucun câblage HIL-DUT n'est autorisé sur ce test.
- Le rapport est un contrôle de développement séparé ; aucune qualification par organisme tiers n'est revendiquée.

## Complément — essai réel PC13

Résultat transmis par l'opérateur le 1 janvier 2027, HIL seule :

| Indicateur | Valeur |
|---|---:|
| Échanges tentés et terminés | 200/200 |
| Erreur | Aucune |
| Transitions brutes | 27 |
| Transitions stables | 26 |
| RTT minimum / moyen / maximum | 23,660 / 24,050 / 24,787 ms |
| Verdict | PASS |

Le retour antérieur de deux campagnes à timeout au premier échange n'a pas été reproduit après le redémarrage et les essais de discrimination. Cause non établie. La communication standard et la lecture PC13 ont ensuite réussi. Le verdict valide le niveau brut et les transitions stables observés, non le temps de réponse GPIO intrinsèque ni toutes les entrées de laboratoire.
