# Évaluation avancée — TP09, TP13, TP15, TP16

En simulation, ouvrir **Démo évaluation**, sélectionner un TP et un scénario nominal ou défaut. Les onglets présentent une synthèse, les résultats individuels, les courbes, le filtre des écarts et l'export JSON. Aucun port série n'est nécessaire.

| TP | Critère nominal |
|---|---|
| TP09 DMA | 100 blocs numérotés, chacun de 32 paires ADC 12 bits ; erreur de chaque moyenne ≤60 mV |
| TP13 Ultrason | 10, 50, 100 cm ; écho avant 30 ms ; erreur ≤max(2 cm, 5 %), trigger ≥10 µs |
| TP15 PID | 601 points à pas de 100 ms, départ 25 ±0,5 °C ; erreur à 60 s ≤2 °C et dépassement observé ≤10 °C |
| TP16 Ordonnancement | périodes des premiers services 10/100 ms ±5 %, premier service dans sa période de libération, 100 réponses dans 0–20 ms |

Le temps d'établissement PID est descriptif : premier instant à partir duquel tous les échantillons restants jusqu'à 60 s se trouvent dans la bande ±2 °C. Il ne constitue pas un critère supplémentaire de réussite et ne renseigne pas sur le comportement au-delà de la fenêtre.

## Format d'import

L'objet JSON comporte strictement les champs `format`, `profile`, `source`, `reference`, `complete`, `lost_records`, `records`. Le format est `stm32-hil-advanced-assessment-v1`, source SYNTHETIC ou EXTERNAL_UNVERIFIED. `complete` est un booléen, `lost_records` un entier non négatif ; la liste contient au plus 2000 éléments.

- TP09 : reference = `{"v1":0.5,"v2":2.5}`, deux paliers distincts entre 0,2 et 3 V ; blocs indexés de 1 à 100, champs `index`, `pairs` (tableau de 32 paires de codes entiers 0–4095, canal 1 puis canal 2). Les paliers s'inversent tous les dix blocs. Conversion nominale 3,3/4095 V par code ; la moyenne par canal sert au verdict, pas chaque point isolé.
- TP13 : reference = `{}` ; un enregistrement pour chacune des distances entières 10, 50, 100 cm. Champs `distance_cm`, `trigger_us` (durée haute, depuis t=0), `echo_start_us`, `echo_end_us` (horodatages relatifs au début), `window_us`. Absence d'écho : les deux fronts nuls (JSON null). Fenêtre inférieure à 30 ms : INCONCLUSIF ; fenêtre complète sans écho : FAIL. Conversion nominale d = 343 × durée de l'écho en µs / 20000 (cm). Il ne s'agit pas de la distance déclarée par un DUT.
- TP15 : reference = `{"target_c":50}`, consigne 30–60 °C ; enregistrements `tick` entier 0–600 (0,1 s par tick), `temperature_c`, `duty_pct` dans 0–100 %. Contrôle aux instants échantillonnés seulement, sans validation de l'algorithme PID.
- TP16 : reference = `{"spacing_ms":37}`, intervalle entier 30–100 ms ; enregistrements `kind` (TASK10, TASK100, EVENT), `index` à partir de 1, `time_ms` (premier service périodique ou fin de traitement de l'événement). Les 100 événements arrivent à 5+(index−1)×spacing_ms. Fenêtre jusqu'à la dernière arrivée +101 ms. L'ensemble attendu des jobs périodiques comprend les libérations dont une période entière tient dans la fenêtre. La gigue affichée est le maximum des écarts absolus entre périodes observées et nominales. Les temps d'exécution, préemptions, priorités et échéances de fin des tâches périodiques ne sont pas authentifiés.

Un élément manquant dans une capture déclarée complète est un écart. Une capture déclarée incomplète ou avec pertes est INCONCLUSIF ; les métriques restent descriptives. Valeurs mal formées, index dupliqués ou hors plage : fichier refusé.

## Génération d'exemples et CLI

```bash
python -c 'import json; from stm32_hil.assessment_demo import make; print(json.dumps(make("TP09", True)))' > tp09_defaut.json
python -m stm32_hil.advanced_assessment tp09_defaut.json --report evaluation_tp09.json
```

Les exemples TP09/13 utilisent des données synthétiques ; TP15 est issu du modèle thermique ; TP16 associe des premiers services périodiques synthétiques aux réponses du modèle d'ordonnanceur. Les fichiers exportés contiennent les résultats, les données comparées, les courbes et l'empreinte SHA-256 de la source. Ils ne sont pas réimportables comme captures.

Les verdicts sont nominaux, conditionnels à la qualité des valeurs et horodatages déclarés ; aucun étalonnage, incertitude instrumentale ni qualification HIL–DUT.
