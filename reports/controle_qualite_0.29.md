# Rapport indépendant de contrôle qualité — PC 0.29.0

## Périmètre

TP09–TP12 conformément aux identifiants du cahier des charges ; extension du simulateur, sans modification du firmware HIL 0.22.0 ni des protections/diagnostics réels. Le code DUT demeure à la charge de l'étudiant.

## Résultats

| Contrôle | Résultat |
|---|---|
| Suite Python, y compris interface Qt hors écran | 218 tests réussis, 0 échec ; une alerte de dépréciation externe pytest/anyio |
| Noyau C et adaptateurs hôte | 5 exécutables de test réussis, firmware inchangé |
| TP09 nominal | 100/100 blocs, erreur maximale 0,366 mV pour 0,50/2,50 V |
| TP10 nominal | 1000/1000 octets, aucune différence |
| TP11 nominal | registre 0x00, 09 F6 → 25,50 °C ; conversions signées testées |
| TP12 nominal | écriture/lecture A5 à 2A |
| Défauts injectés | échec détecté pour perte DMA, corruption UART, NACK I²C, mauvaise adresse SPI |
| Garde des modes, réinitialisation, CSV | tests réussis |
| Inspection graphique 1280 × 800 | quatre tableaux et analyseur I²C inspectés ; la liste des TP défile, titres longs parfois abrégés |

## Recettes opérateur antérieures

Les captures macOS de la version 0.28.0 montrent un thermostat régulé autour de 45 °C malgré une variation d'ambiance 25 → 20 °C, ainsi qu'un régime établi RC de 0,20 V. Elles ne démontrent pas le transitoire RC ni une mesure physique. La différence entre température instantanée et estimation ADC est compatible avec la mesure quantifiée et échantillonnée, sans preuve chronologique dans une image fixe.

## Limites et étapes suivantes

Les tests actuels ne démontrent ni l'exécution de code sur DUT, ni le fonctionnement des périphériques matériels DMA/UART/I²C/SPI. Les chronogrammes idéaux sont générés par le même modèle de référence que les données des transactions ; aucune validation indépendante d'un contrôleur externe n'est réalisée. Les cadences, tailles de blocs, séquences de défaut et mémoire virtuelle sont des choix pédagogiques bornés. La recette macOS 0.29.0 reste à réaliser. Aucun changement de firmware ni câblage n'est requis. Maintenir le verrouillage physique ; développer TP13–TP16 puis qualifier séparément les interfaces protégées.
