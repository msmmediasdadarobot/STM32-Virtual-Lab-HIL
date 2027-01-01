# Analyse de captures en boîte noire

Le programme de la DUT est exclusivement écrit, compilé et téléversé par l'étudiant. L'application ne demande ni sources ni fichiers binaires et n'impose aucun firmware à la DUT. Les critères s'appliquent uniquement aux signaux observés.

## Utilisation
Dans l'application, cliquer sur **Analyser capture JSON** et sélectionner un fichier. Le résultat apparaît dans le journal ; en mode réel diagnostic, cette action reste disponible sans activer les voies. Deux captures synthétiques sont fournies dans `examples/` pour exercer les verdicts.

## Format des captures
Un objet JSON contient :
- profile : TP01, TP02, TP03 ou TP04 ;
- start_us et end_us : bornes de la capture en microsecondes ;
- lost_events : nombre d'événements perdus déclaré par le producteur ;
- events : liste chronologique de fronts, avec time_us, channel (G1, D1, P1), level (0 ou 1, après transition).

Exemple :
```json
{"profile":"TP01","start_us":0,"end_us":1000000,"lost_events":0,"events":[{"time_us":100,"channel":"D1","level":1},{"time_us":500100,"channel":"D1","level":0}]}
```

Le fichier contient des transitions, pas des échantillons d'état initial. Les fronts des stimuli et réponses doivent partager la même base de temps. Le producteur doit garantir une fenêtre exhaustive et déclarer les pertes. Les importations ne constituent pas une preuve de provenance authentifiée.

## Critères
| TP | Critère |
|---|---|
| TP01 | Au moins 10 périodes, 1 Hz ±5 %, duty 50 ±5 points sur chaque période complète |
| TP02 | Au moins 10 pressions/relâchements, réponses correspondantes de D1 dans 50 ms |
| TP03 | Au moins 20 fronts montants G1 espacés de 100 ms, une impulsion P1 par front, délai ≤10 ms |
| TP04 | Au moins 100 périodes, 1 kHz ±1 % |

PASS : critères satisfaits par la capture ; FAIL : valeurs hors seuil, réponse manquante ou incorrecte dans une fenêtre suffisante ; INCONCLUSIF : fenêtre, nombre de stimuli ou intégrité insuffisants. Les TP05 à TP08 ne disposent pas encore de recette indépendante importée ; les tests de modèle existants restent disponibles.

Le diagnostic VCP reste distinct de l'analyse des captures. Aucun flux physique ni attribution de provenance matérielle n'est encore assuré.

## Évaluation conditionnelle des captures D1 échantillonnées (PC 0.15.0)

Le bouton « Analyser capture JSON » accepte aussi les rapports JSON de l'analyseur D1 réel (mode dut_observation, firmware 0.9.0). La fenêtre dédiée propose deux références : qualification lente à 0,25 Hz (4 cycles minimum) et TP01 contractuel à 1 Hz (10 cycles minimum). Les deux utilisent ±5 % sur la fréquence et 50 ±5 points de rapport cyclique. Les rapports incomplets ou interrompus sont inconclusifs ; les données invalides, captures B1 et identités non conformes sont refusées. Le calcul reconstitue des intervalles de transition, pas des fronts exacts.

Pour chaque cycle complet, les trois fronts (montée, descente, montée) sont encadrés entre deux échantillons adjacents. Les bornes de fréquence et du rapport cyclique utilisent ces intervalles. COMPATIBLE : tous les intervalles des cycles observés sont inclus dans les tolérances ; HORS_TOLERANCE : au moins un intervalle est disjoint des tolérances, avec nombre de cycles suffisant ; INCONCLUSIF : nombre de cycles insuffisant ou intervalle chevauchant une limite. Ces conclusions supposent l'absence de fronts non observés et ne couvrent pas l'erreur de base de temps. Elles ne certifient pas le programme étudiant. Les verdicts de la méthode à fronts horodatés ci-dessus restent distincts. L'origine de fichiers importés n'est pas authentifiée.

La ligne de commande équivalente est :
```bash
python -m stm32_hil.sampled_validation hil_d1.json --reference qualification --report evaluation_d1.json
```
Utiliser --reference tp01 pour la référence contractuelle.
