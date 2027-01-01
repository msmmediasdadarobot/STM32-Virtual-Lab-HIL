# Contrôle qualité 0.20.1 — Diagnostic analogique

- Données opérateur 0.20.0 : 1000/1000, concordance CSV/JSON exhaustive, fréquence de franchissement 50 Hz, près des rails, FAIL des plateaux et du nombre de fronts, cadence 999,999 éch./s, STOP confirmé.
- Le Vpp négatif était une erreur de libellé et de calcul : différence signée des médianes des phases de commande. Le Vpp mesure maintenant max−min des points ; delta des phases conservé séparément.
- Alerte indicative 50/60 Hz lorsque la fréquence et les saturations sont compatibles, sans diagnostic causal automatique.
- Recalcul des données opérateur : Vpp nominal 3,3 V, verdict FAIL inchangé ; alerte déclenchée.
- Tests Python : 125/125 PASS, dont inversion des phases et saturation 50 Hz ; un avertissement de dépendance pytest.
- Aucun changement firmware, pas de nouveau téléversement.
- Reste à vérifier physiquement : continuité, choix des broches, sortie DAC et entrée ADC. Ne pas qualifier l'oscilloscope pour DUT avant résolution.

Le second essai opérateur 0.20.1 a reçu 1000/1000 points et confirmé STOP ; pas de signal 10 Hz, médianes 0,556/0,329 V, max 1,373 V. Recette FAIL ; diagnostic DC séparé requis.
