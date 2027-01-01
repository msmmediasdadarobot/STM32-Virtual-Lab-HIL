# Contrôle qualité — 0.21.0

- Deuxième acquisition physique opérateur (0.20.1) : CSV/JSON concordants sur 1000/1000 horodatages et codes ADC, période inter-échantillons 999–1001 µs, STOP confirmé, DAC déclaré relâché. Médianes 690 et 408,5 codes (0,556 et 0,329 V), min 0 et max 1704 codes (1,373 V), aucune traversée 2048. FAIL confirmé ; la cause matérielle n'est pas établie.
- Les nouveaux tests isolent la mesure passive PA0 du stimulus PA4. Même ADC et mêmes timings que l'oscilloscope ; sortie DAC désactivée durant la mesure passive. Le DAC statique est borné à 8 secondes nominales, STOP disponible pendant l'impulsion, aucune commande générique active. Le statut logiciel n'est pas une mesure physique.
- Tests Python 130/130 PASS (5 nouveaux cas DC incluant refus ancien firmware, mauvais niveau, pas de PASS électrique DAC) ; avertissement de dépendance pytest.
- C hôte : 5 exécutables PASS, dont nouvelles assertions de refus d'impulsion concurrente, délai et STOP. Compilation Cortex-M4 réussie deux fois, images HEX identiques.
- Seuils ±120 codes et 1,5–1,8 V retenus comme critères de dépistage, non comme spécifications métrologiques. L'horloge et la référence ADC sont nominales.
- Pas de test physique de 0.21.0 dans cet environnement. La DUT reste déconnectée et aucune qualification électrique globale n'est accordée. Attendre ADC GND/3,3 V et valeur du multimètre PA4 avant de reprendre la boucle.

## Recette physique opérateur — 1 janvier 2027

- DAC PA4 : 1,65 V mesuré au multimètre pour code 2048, consigne nominale 1,6504 V ; expiration de 8 s, STOP confirmé, aucun défaut signalé. Mesure communiquée par l'opérateur, sans caractérisation métrologique du multimètre.
- ADC PA0 à GND : 1000/1000, médiane 0, min/max 0/62 codes ; PASS.
- ADC PA0 à 3,3 V : 1000/1000, médiane 4091 (3,2968 V nominal), min/max 4040/4095 codes ; PASS.
- Boucle locale résistive PA4–PA0 : JSON opérateur et capture d'écran concordants ; recalcul complet du résumé avec summarize() identique au rapport. 1000/1000, durée nominale 0,999 s, cadence 1000 éch./s, intervalles 999–1001 µs, fréquence 10,000100 Hz nominale, 10 fronts montants/9 descendants, 50 % des points au-dessus ou au seuil 2048. Médianes 1020/3071 codes (0,821978/2,474799 V), différence 1,652821 V, Vpp brut 1,740659 V (min/max 991/3151 codes). Aucun point près des rails, STOP confirmé, aucune erreur. PASS sur tous les critères du logiciel.
- HEX fourni : SHA-256 a26d2e138c8d6ecc079bacb036e9d3cd9bb5896a18a13afbc94c752c81c1097b, identique au HEX du dépôt ; ceci ne remplace pas une lecture de la mémoire flash.
- La cause des anciens échecs n'est pas établie. Essai local réussi, pas de qualification électrique HIL–DUT, pas de revendication d'étalonnage absolu ni de bande passante générale. Les mesures individuelles du DAC et ADC sont fondées sur les rapports textuels opérateur. La carte et la GUI ont été testées par l'opérateur, pas directement depuis l'environnement de développement.
