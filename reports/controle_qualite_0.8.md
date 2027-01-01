# Rapport de contrôle qualité — HIL v0.8.0 DAC

Date : 1 janvier 2027.

| Contrôle | Résultat |
|---|---|
| Recette ADC v0.7 physique | PASS 20/20 ; VREF+ estimée 3315,68 mV, étendue 4,45 mV |
| Tests ciblés Python protocole et série | 40/40 |
| Tests C hôte | 3 campagnes PASS ; DAC valide, commande invalide et défaut simulé |
| Compilation ARM Cortex-M4 Zig 0.15.2 | PASS |
| HEX | 7428 octets, checksum, adresses, vecteurs vérifiés |
| Reproductibilité HEX | Deux builds identiques |
| Émulation Unicorn | PASS : DAC mode interne, ADC2_IN17, DAC désactivé avant ACK et ARM refusé ; valeurs MMIO simulées |
| Recette DAC physique | À effectuer |
| Suite graphique complète | Non réexécutée |

SHA256 HEX : 27e0a0e2a8794c2ce2bad796b60dc755828525df30d8eb34aef77fe7c9960a8d.
SHA256 binaire : 4dd5682a4913aa78671e627bc9e9531dcedb8046c6c16fedbcf1c07e5660138a.

## Limites
- La boucle DAC-ADC interne est ratiométrique et partage VREF+ : elle ne démontre pas l'exactitude absolue des convertisseurs ni les performances d'une sortie externe. ADC2 et DAC1 sont couplés sans buffer ; le temps d'établissement réel reste à vérifier.
- Seuil de recette de développement : ±100 codes, soit environ 2,44 % de pleine échelle, non spécification métrologique. Le firmware n'autorise que 1024, 2048 et 3072, avec sortie interne désactivée avant ACK. Pas de forme d'onde continue.
- La désactivation enregistrée indique une relecture de DAC_CR, pas une mesure d'impédance. Les délais sont logiciels ; les MMIO de l'émulation ne modélisent ni l'analogique ni la précision.
- HIL seule obligatoire ; aucune voie de laboratoire, aucun code DUT, aucun raccordement HIL-DUT ni ADC/DAC externe qualifié. Les anciennes images sont conservées.
- Contrôle de développement séparé, non certification tierce.

## Recette physique — 1 janvier 2027
Journal opérateur : firmware 0.8.0-dac, hil_dac_test_ok, 3/3, dac_verdict=PASS, stop_ack=true, hello_attempts=1, error=null. Codes DAC 1024, 2048, 3072 ; ADC2 1021, 2043, 3067 ; écarts -3, -5, -5 codes. Écart absolu maximal 5 codes (0,122 % de pleine échelle 4095), soit environ 4,05 mV équivalents avec VREF+ estimée 3315,68 mV au test précédent. DAC désactivé et auto-release déclaré à chaque mesure. La chaîne interne est validée au sens du critère de recette. Cette différence n'est pas une mesure indépendante d'exactitude DAC ou ADC, car les deux partagent la référence.
