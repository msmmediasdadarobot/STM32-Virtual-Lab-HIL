# Évaluation numérique — TP01 à TP05

En Simulation, **Démo évaluation** propose deux scénarios pour chacun des 16 TP principaux. Les cinq premiers disposent de résultats détaillés, graphiques de fréquence, rapport cyclique, latence et chronogrammes selon le TP. Le filtre des écarts et l'export JSON sont accessibles dans la fenêtre d'évaluation.

| TP | Critères |
|---|---|
| TP01 | Au moins 10 périodes de D1, 1 Hz ±5 %, rapport cyclique 50 ±5 points |
| TP02 | Au moins 20 transitions G1, dont 10 montantes et 10 descendantes ; une transition D1 de même état par stimulus, délai 0–50 ms |
| TP03 | Au moins 20 fronts montants G1 espacés de 100 ms ; une impulsion P1 complète par stimulus, début 0–10 ms après stimulus |
| TP04 | Au moins 100 périodes P1, 1 kHz ±1 % |
| TP05 | 100, 500 et 1000 Hz ; au moins dix cycles G3 par consigne, fréquence d'entrée à ±1 % de la consigne ; au moins dix lectures DUT par consigne à ±2 % de la consigne |

TP02: espacer les stimuli de strictement plus de 50 ms pour éviter une ambiguïté aux frontières. TP02 et TP03: observer jusqu'à la fin du délai après le dernier stimulus. TP03: le front descendant de réponse doit précéder le stimulus suivant. Les réponses spontanées antérieures aux stimuli et les réponses multiples sont rejetées. Une durée d'observation insuffisante est INCONCLUSIF ; une absence de cycles dans une fenêtre assez longue est FAIL.

TP05: une consigne manquante, un nombre insuffisant de lectures ou un signal d'entrée non conforme rend l'évaluation concernée INCONCLUSIF. Les lectures sont des valeurs déclarées issues du DUT, pas des fréquences reconstruites automatiquement depuis le signal d'entrée. Leur ordre est déclaré ; aucune association temporelle individuelle n'est authentifiée. La tolérance de ±1 % de l'entrée et les dix cycles et lectures sont des critères de recette de ce format.

## Format

Objet strict avec quatre champs:
- `format`: `stm32-hil-digital-assessment-v1`.
- `profile`: TP01 à TP05.
- `source`: SYNTHETIC ou EXTERNAL_UNVERIFIED.
- `scenarios`: un scénario pour TP01–04, jusqu'à trois pour TP05.

Un scénario contient `start_us`, `end_us`, `lost_events` (entiers non négatifs), `events`, une liste de 5000 fronts maximum. Chaque front comporte `time_us` (microsecondes), `channel`, `level` (entier 0/1). Les transitions sur chaque canal alternent et les événements sont chronologiques. Aucun niveau initial n'est supposé dans les chronogrammes avant le premier front. TP05 ajoute `reference_hz` (100, 500, 1000, entière), `reported_hz` (liste de lectures finies, non négatives, en Hz). Les pertes déclarées rendent le scénario INCONCLUSIF. Si plusieurs scénarios sont fournis, un FAIL confirmé demeure prioritaire sur un INCONCLUSIF dans un autre scénario.

Les captures JSON TP01–TP04 du format historique restent utilisables via leur import d'origine ; elles ne sont pas converties automatiquement vers cette fenêtre détaillée.

## Exécution en ligne de commande

```bash
python -c 'import json; from stm32_hil.assessment_demo import make; print(json.dumps(make("TP05", True)))' > tp05_defaut.json
python -m stm32_hil.digital_assessment tp05_defaut.json --report evaluation_tp05.json
```

Codes retour : 0 PASS, 2 FAIL/INCONCLUSIF, 1 erreur de lecture ou format. Le rapport JSON contient les éléments évalués, les graphes et la capture fournie, avec son empreinte SHA-256 ; il n'est pas un fichier de capture réimportable.

Les critères sont nominaux, sans modèle d'incertitude instrumentale. Aucune provenance, horloge, liaison ni identité du DUT n'est authentifiée. Les démonstrations ne nécessitent ni carte ni activation de sortie.
