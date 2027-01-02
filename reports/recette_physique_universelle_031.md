# Rapport de recette physique locale — firmware universel 0.31.0

## Configuration
Carte HIL NUCLEO-L476RG, firmware 0.31.0-universal-status, application PC 0.32.0, protocole 1, macOS. Port déclaré : /dev/cu.usbmodem1403. Campagne locale sans DUT. Résultats communiqués par l'opérateur le 2 janvier 2027, dont sortie du consolidateur hors ligne.

| Contrôle | Résultat | Verdict |
|---|---|---|
| Sécurité initiale | SAFE_IDLE, sorties inactives | PASS |
| B1 initial | 12 000/12 000, 1 kHz, 23 transitions stables, 999–1001 µs | PASS |
| PWM local | 25,075 / 50,050 / 75,025 %, fréquence nominale 999,001 Hz, STOP acquitté | PASS |
| Analogique local | 1 000/1 000, 0,822 / 2,475 V nominaux, 10 Hz, STOP acquitté | PASS |
| B1 final | 12 000/12 000, 1 kHz, 20 transitions stables, intervalles 1000 µs | PASS |
| Sécurité finale | SAFE_IDLE, sorties inactives | PASS |

Rapport consolidé : `hil_receipt_031.json` ; verdict communiqué `PASS_LOCAL_REPORTS`, six contrôles PASS. Les mesures nominales utilisent les bases temporelles et de tension internes ; aucun étalonnage externe n'est revendiqué.

## Conclusion et limites
Les recettes locales sélectionnées sont réussies sur la carte déclarée. La réutilisation séquentielle des instruments après changement de montage ne présente pas de régression observée. Les six empreintes des rapports sources sont présentes dans le résultat communiqué. Les fichiers bruts ne sont pas joints au dépôt ; la cohérence est rapportée par le consolidateur exécuté chez l'opérateur, pas recalculée indépendamment ici. Les empreintes ne certifient ni provenance, identité, chronologie ou câblage. Les autres diagnostics éventuels ne sont pas couverts par cette campagne. Aucune qualification électrique HIL–DUT, ni autorisation de sortie générale : `qualified:false`, `lab_outputs_enabled:false`.
