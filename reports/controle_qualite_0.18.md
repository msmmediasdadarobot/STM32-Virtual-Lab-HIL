# Contrôle qualité 0.18.0 — PWM capture

- Recette graphique 0.17.0 : PASS physique, 12 000/12 000, 52 transitions ; CSV/JSON comparés exhaustivement et résumé recalculé conforme.
- Tests Python : 112/112 PASS (un avertissement d'une dépendance pytest), dont garde d'isolement, refus d'un firmware incorrect, trames ACK invalides, valeurs incohérentes, STOP et seuils.
- Tests C hôte : quatre campagnes PASS, dont nouveaux tests commande whitelisted, résultat mesuré retourné, rejet et passage en défaut.
- Compilation ARM Cortex-M4 : deux builds, BIN et HEX identiques. Firmware de recette dédié.
- Brochage de référence : DS10198 Rev 11 tableau 17 (PA5 AF1 TIM2_CH1, PA8 AF1 TIM1_CH1), UM1724 Rev 17 tableau 32 (CN10-11 et CN10-23). RM0351 input capture TIM1.
- Recette physique 0.18.0 : non réalisée. Registres et fronts ne sont pas validés par les tests hôte ; essai local sur HIL requis.
- L'activation est bornée par SysTick et une limite d'itérations ; ce n'est pas une protection indépendante matérielle. La réponse positive est envoyée après libération logicielle de PA5. Montage HIL seule obligatoire.
- Timer générateur et timer mesure utilisent la même horloge HSI16 (pas d'étalonnage absolu) ; une période complète par point. Non qualifié pour mesures générales, DUT ou laboratoire. Pas d'interface graphique PWM pour ce lot ; CLI d'abord.

## Recette physique opérateur
PASS 3/3, aucun échec, STOP confirmé. Référence 25 % : T=1001 ticks, haut=251 ticks, 999,001 Hz et 25,075 %. Référence 50 % : T=1000, haut=500, 1000 Hz et 50 %. Référence 75 % : T=1001, haut=751, 999,001 Hz et 75,025 %. Les rapports et fréquences ont été recalculés à partir des ticks : accord avec le rapport et les critères. HSI16 partagé, aucune qualification métrologique absolue ni intercartes.
