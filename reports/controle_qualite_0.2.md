# Rapport de contrôle qualité — livraison 0.2.0
Date : 1 janvier 2027.

## Périmètre et résultats

| Campagne | Résultat observé |
|---|---|
| Suite Python, Linux, Qt offscreen | 39/39 réussis (1,97 s) |
| C11 : noyau diagnostic, flags -Wall -Wextra -Werror | PASS |
| C11 : machine d'états de commande, même compilation | PASS |
| C11 : adaptateur UART avec HAL fictif, même compilation | PASS |
| Intégration Python–C via subprocess stdio | 3 tests réussis dans la suite Python |
| Analyse de captures TP01–TP04 | Tests nominaux, hors tolérance, réponses manquantes, pertes déclarées et format invalide |
| Interface | Import de capture en mode diagnostic et verrouillage de START vérifiés |

Commandes : `python -m pytest -q` (avec cc disponible) et `sh scripts/test_firmware_host.sh`. Linux est l'unique OS exécuté ; la compilation des tests est hôte et non ARM.

## Contrôle fonctionnel

- La commande active est limitée au contrôleur fixture. L'adaptateur non fixture est refusé même si son callback qualification retourne vrai.
- Tests de transitions, limites de consigne, doublon exact, réutilisation incompatible de séquence, STOP prioritaire, perte de heartbeat et de qualification ; le défaut est verrouillé jusqu'à une réinitialisation.
- L'adaptateur HAL diagnostic testé avec fonctions factices conserve le refus des commandes actives, gère le wrap de l'horloge et signale les échecs TX.
- Les verdicts de capture ne dépendent ni du code ni du binaire étudiant. Aucun firmware DUT n'est livré. Les exemples de capture sont synthétiques.
- Les deux documents Word contractuels sont conservés.

## Exigences et limites

| Exigence | Avancement |
|---|---|
| F01 F09 / V02 V03 V07 | Extension vérifiée sur hôte ; véritable UART, OE, GPIO, watchdog, débit et latence matériels non qualifiés |
| F02 F03 F04 | Profils de simulation existants ; machine de commande et codecs d'acquisition ajoutés ; pilote d'acquisition physique absent |
| F05 / V09 | Oracle sur traces importées TP01–TP04 ; origine non authentifiée, ni TP05–TP16 ni banc matériel validés |
| F06 / V10 | Export de simulation antérieur préservé ; verdict d'import dans journal, rapport et preuves persistantes à compléter |
| V01 V04 V05 | Schéma de shield, étalonnage et mesures physiques encore requis |

L'intégration HAL ne constitue pas un projet CubeIDE autonome. Le vrai HAL STM32, le fichier .ioc, la chaîne ARM et les cartes ne sont pas disponibles dans l'environnement d'essai. Aucun binaire n'est livré. Le polling UART est limité au diagnostic ; acquisition temps réel DMA et priorisation des flux doivent être conçues et mesurées séparément. Le test de l'horloge de fixture ne prouve pas le délai de désarmement physique. La récupération d'un FAULT nécessite une réinitialisation de la fixture, pas seulement STOP.

Le validateur contrôle les périodes complètes et la correspondance des fronts ; il dépend de la complétude et de l'horodatage déclaré du fichier importé. La durée des impulsions EXTI n'est pas un critère spécifié au-delà de la réponse à un front. Aucune preuve physique n'est déduite des captures synthétiques. Les tests du modèle de simulation restent différents des verdicts sur trace.

Le contrôle est séparé des documents techniques ; il est exécuté par le développeur, pas par un laboratoire tiers.

## Conclusion
La livraison augmente la couverture logicielle et prépare l'intégration cible. Le MVP reste exploitable sans matériel ; L0/L1 ne sont pas clôturés contractuellement. La mise en service réelle exige le shield qualifié et la recette sur les deux cartes.
