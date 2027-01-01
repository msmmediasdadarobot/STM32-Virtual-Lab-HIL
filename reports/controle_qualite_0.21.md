# Contrôle qualité — 0.21.0

- Deuxième acquisition physique opérateur (0.20.1) : CSV/JSON concordants sur 1000/1000 horodatages et codes ADC, période inter-échantillons 999–1001 µs, STOP confirmé, DAC déclaré relâché. Médianes 690 et 408,5 codes (0,556 et 0,329 V), min 0 et max 1704 codes (1,373 V), aucune traversée 2048. FAIL confirmé ; la cause matérielle n'est pas établie.
- Les nouveaux tests isolent la mesure passive PA0 du stimulus PA4. Même ADC et mêmes timings que l'oscilloscope ; sortie DAC désactivée durant la mesure passive. Le DAC statique est borné à 8 secondes nominales, STOP disponible pendant l'impulsion, aucune commande générique active. Le statut logiciel n'est pas une mesure physique.
- Tests Python 130/130 PASS (5 nouveaux cas DC incluant refus ancien firmware, mauvais niveau, pas de PASS électrique DAC) ; avertissement de dépendance pytest.
- C hôte : 5 exécutables PASS, dont nouvelles assertions de refus d'impulsion concurrente, délai et STOP. Compilation Cortex-M4 réussie deux fois, images HEX identiques.
- Seuils ±120 codes et 1,5–1,8 V retenus comme critères de dépistage, non comme spécifications métrologiques. L'horloge et la référence ADC sont nominales.
- Pas de test physique de 0.21.0 dans cet environnement. La DUT reste déconnectée et aucune qualification électrique globale n'est accordée. Attendre ADC GND/3,3 V et valeur du multimètre PA4 avant de reprendre la boucle.
