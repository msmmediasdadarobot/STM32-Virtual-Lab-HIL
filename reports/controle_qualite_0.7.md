# Rapport de contrôle qualité — HIL v0.7.0 ADC

Date : 1 janvier 2027.

| Contrôle | Résultat |
|---|---|
| Recette PWM v0.6, HIL physique | 3/3, variation de LED observée, STOP confirmé ; forme d'onde non mesurée |
| Tests ciblés Python protocole et série | 36/36 |
| Tests C hôte | 3 campagnes PASS ; lecture ADC valide et timeout simulé, refus ARM |
| Compilation ARM Cortex-M4 Zig 0.15.2 | PASS |
| HEX | 6444 octets, checksum, vecteurs et adresse vérifiés |
| Reproductibilité | Deux builds identiques |
| Émulation Unicorn | PASS : configuration ADC1, données ADC et calibration simulées, refus ARM |
| Recette ADC physique | À effectuer |
| Suite graphique complète | Non réexécutée |

SHA256 HEX : 74db0fe140bfa93dd34b9794e9dd69123a06fe62f520a1fbb0f5f471fa625f82.
SHA256 binaire : b8a79e37702929c78863de94198d4610efeb627ca5b4d9b6e22084b03fb230e5.

## Limites
- ADC1_IN0 VREFINT est une voie interne ; aucun ADC externe n'est qualifié. La tension est une estimation à partir d'un étalonnage usine, pas une mesure indépendante. Les seuils 2800–3600 mV et étendue ≤50 mV ont été choisis pour ce diagnostic sur NUCLEO 3,3 V, pas pour caractériser sa précision.
- L'image ne pilote aucune sortie, ni PWM ni DAC. Les anciennes images restent disponibles ; aucun code DUT fourni.
- L'émulation utilise des MMIO et des données analogiques fictifs ; elle ne prouve pas le comportement du silicium, les délais de démarrage ou les erreurs de mesure.
- L'entrée ADC externe, DAC, acquisition DMA, cartographie HIL-DUT et firmware universel restent à qualifier.
- Contrôle de développement séparé ; pas de certification tierce.

## Recette physique — 1 janvier 2027
Journal opérateur : 0.7.0-adc, hil_adc_test_ok, 20/20 conversions, error=null, verdict PASS. Code ADC min 1490, max 1492 ; calibration usine lue 1648. VREF+ estimée : minimum 3313,67 mV, moyenne 3315,68 mV, maximum 3318,12 mV, étendue 4,45 mV. RTT : 30,959/31,755/34,008 ms (min/moy/max). La stabilité de la voie interne et l'estimation VREF+ sont confirmées pour cette campagne. Ne pas interpréter l'étendue comme une mesure d'exactitude ni le RTT comme période d'échantillonnage. Aucune entrée externe qualifiée.
