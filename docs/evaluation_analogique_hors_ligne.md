# Évaluation analogique hors ligne — TP07 et TP08

## Démarrage

Lancer `python -m stm32_hil`, sélectionner SIMULATION, cliquer sur **Démo évaluation** et choisir une campagne nominale ou avec défaut TP06, TP07, TP08 ou TP14. Aucune carte ni importation manuelle n'est nécessaire. Les huit campagnes sont synthétiques.

L'importation de captures externes demeure disponible via **Importer JSON**, ainsi que l'export des rapports d'évaluation. Dans l'espace réel, l'analyse des fichiers ne commande pas le matériel.

## Critères

| TP | Consignes (V) | Captures requises | Critère |
|---|---|---|---|
| TP07 ADC | 0,3 ; 1,5 ; 2,8 | Codes entiers 0–4095 | Tension reconstruite, erreur absolue ≤60 mV |
| TP08 DAC | 0,5 ; 1,5 ; 2,5 | Tensions mesurées en V | Erreur absolue ≤60 mV |

Il faut au moins dix échantillons par consigne et aucune perte déclarée pour obtenir PASS. La reconstruction ADC est nominale : V = 3,3 × code / 4095. L'erreur est V − consigne. La valeur en LSB équivalents est l'erreur en volts multipliée par 4095/3,3 ; ce n'est pas une mesure de la résolution effective.

L'incertitude absolue u est une borne sur l'erreur, incluant les contributions de mesure, de référence et de consigne. Un échantillon est PASS si l'intervalle [erreur − u, erreur + u] est intégralement inclus dans [−0,060 ; +0,060] V. Il est FAIL si les deux intervalles sont disjoints et INCONCLUSIF sinon. Un scénario avec pertes est inconclusif. Un défaut certain sur un scénario sans pertes entraîne FAIL ; les données manquantes ou insuffisantes ne permettent pas PASS.

L'onglet Transfert affiche la référence idéale et les moyennes disponibles sans perte déclarée. Une estimation descriptive du gain et de l'offset est fournie si les trois consignes comportent assez de données sans pertes. Les points à moins de 10 mV des rails nominaux sont comptés ; cela constitue un indice et non un diagnostic causal de saturation. L'onglet Échantillons affiche les erreurs individuelles. Les évaluations PWM disposent également d'un onglet Comparaison et d'un détail par cycle.

## Format de campagne externe

Exemple incomplet, à étendre aux trois consignes avec au moins dix valeurs chacune :

```json
{
  "format": "stm32-hil-analog-assessment-v1",
  "profile": "TP07",
  "source": "EXTERNAL_UNVERIFIED",
  "error_uncertainty_v": 0.005,
  "scenarios": [
    {"reference_v": 0.3, "lost_samples": 0, "samples": [372, 373, 372]}
  ]
}
```

Pour TP08, les valeurs de samples sont des tensions en volts entre 0 et 3,3. La source externe exige une incertitude strictement positive. Exemples synthétiques dans `examples/` :

- `tp07_analog_nominal_synthetique.json`
- `tp07_analog_defaut_synthetique.json`
- `tp08_analog_nominal_synthetique.json`
- `tp08_analog_defaut_synthetique.json`

Analyse en ligne de commande :

```bash
python -m stm32_hil.analog_assessment examples/tp07_analog_nominal_synthetique.json --report evaluation_tp07.json
```

Codes de retour : 0 PASS, 2 FAIL ou INCONCLUSIF, 1 entrée refusée/erreur de fichier.

## Domaine de validité

Le rapport se limite aux données fournies et à leur incertitude déclarée. Il n'authentifie pas la consigne physique, l'origine des mesures ou le câblage. Il ne qualifie pas les liaisons HIL–DUT. Une campagne synthétique teste l'évaluateur et non l'exécution du programme étudiant. Firmware et règles de sécurité inchangés.
