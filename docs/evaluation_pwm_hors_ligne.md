# Évaluation PWM hors ligne — TP06 et TP14

L'application PC analyse des campagnes de fronts numériques P1 fournies sous forme JSON sans communiquer avec une carte. La simulation de référence et le firmware HIL 0.31.0 restent distincts de cette fonction.

## Protocole de validation

| Profil | Consignes obligatoires | Fréquence / période | Grandeur vérifiée |
|---|---|---|---|
| TP06 moteur | 0,5 ; 1,5 ; 2,5 V | 1 kHz ±1 % | rapport cyclique 100 × V / 3,3, ±3 points |
| TP14 servo | 0 ; 90 ; 180 degrés | période 19 à 21 ms | impulsion 1000 + 1000 × angle / 180 µs, ±50 µs |

Chaque consigne exige au moins dix cycles complets montant–descendant–montant. Pour une incertitude absolue maximale déclarée de ±u µs par front, les intervalles conservateurs de durée sont valeur mesurée ±2u. Le rapport cyclique est borné à partir des intervalles de durée haute et de période.

Un cycle est PASS si ses intervalles sont entièrement dans les tolérances, FAIL si l'un est entièrement hors tolérance, INCONCLUSIF sinon. Une campagne est FAIL si au moins un cycle évalué est FAIL ; PASS exige toutes les consignes, dix cycles au minimum par consigne, aucun événement perdu et tous les cycles PASS. Les autres cas sont INCONCLUSIF.

## Utilisation

1. Lancer `python -m stm32_hil` depuis l'environnement Python du projet.
2. En simulation, cliquer sur **Importer JSON** ; dans l'espace diagnostic, utiliser **Analyser capture JSON**.
3. Choisir un fichier de campagne. Lire le verdict, les mesures par consigne et la provenance.
4. Exporter l'évaluation JSON dans un fichier distinct.

Exemples de démonstration dans `examples/` :

- `tp06_pwm_nominal_synthetique.json` : PASS.
- `tp06_pwm_defaut_synthetique.json` : FAIL.
- `tp14_pwm_nominal_synthetique.json` : PASS.
- `tp14_pwm_defaut_synthetique.json` : FAIL.

Utilisation en ligne de commande :

```bash
python -m stm32_hil.pwm_assessment examples/tp06_pwm_nominal_synthetique.json --report evaluation_tp06.json
```

Code de retour : 0 (PASS), 2 (FAIL ou INCONCLUSIF), 1 (entrée refusée ou erreur de fichier).

## Format de capture

Exemple volontairement incomplet : un cycle à une seule consigne ne suffit pas à obtenir PASS.

```json
{
  "format": "stm32-hil-pwm-assessment-v1",
  "profile": "TP06",
  "source": "EXTERNAL_UNVERIFIED",
  "edge_uncertainty_us": 1,
  "scenarios": [
    {
      "reference": 0.5,
      "start_us": 0,
      "end_us": 1000,
      "lost_events": 0,
      "events": [
        {"time_us": 0, "channel": "P1", "level": 1},
        {"time_us": 152, "channel": "P1", "level": 0},
        {"time_us": 1000, "channel": "P1", "level": 1}
      ]
    }
  ]
}
```

Les horodatages sont exprimés en microsecondes et ordonnés. Chaque scénario contient les fronts alternés de la seule voie P1. Les sources externes doivent déclarer une incertitude positive ; les exemples artificiels portent l'indication SYNTHETIC. Le rapport conserve les mesures, les intervalles, les verdicts et l'empreinte SHA-256 du fichier d'entrée.

## Domaine de validité

Le verdict est conditionné par l'exhaustivité des fronts, la consigne et l'incertitude déclarées. Il ne certifie ni l'origine des données, ni l'étalonnage de l'instrument, ni l'application physique de la consigne. Une campagne synthétique démontre le calcul, pas l'exécution du programme étudiant. Aucun câblage ou activation de sortie HIL n'est requis.
