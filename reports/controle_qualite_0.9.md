# Rapport de contrôle qualité — HIL v0.9.0 pré-recette D1

Date : 1 janvier 2027.

| Contrôle | Résultat |
|---|---|
| Recette DAC v0.8 physique | PASS 3/3, erreur maximale 5 codes, STOP confirmé |
| Tests ciblés Python protocole/série | 44/44 |
| Tests C hôte | 3 campagnes PASS, capture D1/B1 et refus SET |
| Compilation ARM Cortex-M4 Zig 0.15.2 | PASS |
| HEX | 7404 octets, checksum, vecteurs et adresses contrôlés |
| Reproductibilité HEX | Deux builds identiques |
| Émulation Unicorn | PASS : PC7/PC13 entrées sans pull, quatre combinaisons IDR simulées et refus ARM |
| Brochage documentaire | UM1724 Rev 17, table 32 : PC7 CN10-19, PC13 CN7-23 ; table 23 : D9 = PC7 |
| Pré-recette électrique D1 | À effectuer sur HIL seule |
| Suite graphique complète | Non réexécutée |

SHA256 HEX : 67f9c3c7587362c6399b12203755f9f8f51774d7ffc779432b0b0cb5758dc017.
SHA256 binaire : 96c1534dd9b6d365abba20e79690ff62827619ca14c6f6878aaf4bf446ec905b.

## Limites et décisions de développement
- Test via B1 et résistance série 1–4,7 kΩ sur une carte unique ; ne qualifie ni le shield, ni le signal d'une DUT. Le brochage est vérifié par documentation, pas par mesure physique.
- Le rapport contient les deux niveaux échantillonnés et l'horodatage de trame HIL. Échantillonnage sur requête série, horodatage à résolution milliseconde : ne pas utiliser comme analyseur logique rapide ; ni latence de propagation ni fréquence PWM ne sont qualifiées.
- Accord ≥95 % et deux transitions stables par voie sont des seuils de recette choisis pour détecter la continuité de la liaison et éviter un faux PASS à niveau constant. Ils ne remplacent pas des mesures électriques.
- La qualification électrique de l'interface protégée HIL-DUT est toujours obligatoire avant connexion ; aucune nouvelle voie active du laboratoire et aucun programme DUT livré. Toutes les affectations du fichier pinout.json restent désactivées.
- Contrôle de développement distinct, non certification tierce.

## Recette physique — pré-recette locale D1
Journal opérateur : firmware 0.9.0-d1-input, hil_d1_preflight_ok, requested=attempted=completed=120, error=null, mismatches=0, stable_transitions=5, reference_transitions=5, agreement_pct=100, verdict=PASS. RTT min/moy/max 28,751/29,101/29,873 ms. Liaison résistive PC13–PC7 sur la HIL seule : recette de continuité logique réussie. Le CLI v0.8 refusait --d1-test avant git pull ; v0.9.0 a été confirmé et le test a abouti après mise à jour. Ni la DUT ni le shield ne sont qualifiés par cet essai.
