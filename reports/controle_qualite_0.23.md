# Rapport de contrôle qualité — Application PC 0.23.0

## Recette physique du firmware universel 0.22.0 (preuves opérateur)

| Contrôle | Résultat |
|---|---|
| HELLO/CAPS | Firmware 0.22.0-universal-diag identifié ; non qualifié |
| LED PA5 | Deux campagnes 3/3, IDR haut, libération automatique et STOP confirmés |
| B1 tamponné | 5 acquisitions de 12 000/12 000 points ; 32, 26, 26, 39 et 18 transitions stables, 1 000 Hz nominal, écarts enregistrés 1 000 µs |
| PWM PA5 | 3/3 aux références 25/50/75 %, registres conformes, libération et STOP confirmés |
| Capture PWM PA8 | PASS 3/3 après changement de montage et RESET ; période 1001 ticks, durées hautes 251/501/751 ticks, 999,001 Hz nominal, rapports 25,075/50,050/75,025 %, écart maximal 0,075 point |
| Oscilloscope PA4–PA0 | PASS 1000/1000, 10 Hz nominal, plateaux 0,821978/2,474799 V nominaux, écart temporel 999–1001 µs, STOP et libération confirmés |
| Réutilisation TIM2 B1 → PWM → B1 | Enchaînement rapporté sans RESET intermédiaire ; trois impulsions PWM conformes, acquisition finale 12000/12000, 18 transitions stables |

Le défaut initial CAPTURE_FAILED a provoqué le verrouillage HIL_FAULT ; STOP a confirmé l'arrêt sans déverrouillage. Un essai ultérieur est passé après RESET et câblage via les connecteurs Arduino. La cause initiale de la capture défaillante n'est pas établie. Les changements de port 1203 → 1303 sont observés. Les rapports opérateur sont des extraits de terminal, non des enregistrements métrologiques indépendants. L'accord fréquentiel repose sur la même horloge nominale, les tensions sur une échelle nominale. La recette TP02 protégée, D1 universel en observation DUT et DC universel ne sont pas qualifiés par ces essais. La transition analogique → B1 a comporté une modification de câblage hors tension : ce n'est pas une preuve de réutilisation TIM2 sans RESET.

## Contrôle de l'application PC
- Séparation des espaces simulation et diagnostic réel ; accès aux cinq dialogues existants et à l'analyse hors ligne.
- Les contrôles d'armement et de démarrage restent désactivés en réel ; aucun nouveau transport de stimulation. Conservation des confirmations des montages et de la protection TP02 dans les dialogues.
- Sélection de port : un ST-Link unique peut être présélectionné, plusieurs candidats requièrent un choix ; le port précédemment sélectionné est préservé uniquement s'il existe encore. La présélection ne prouve pas l'identité HIL. Boutons interdits lorsque le port n'est pas sélectionné.
- Tests nouveaux : navigation, ambiguïté et disparition de port, dialogue PWM routé vers la sélection, choix unique ST-Link et import JSON en réel.
- Le statut affiché indique « Non qualifié · verrouillé », pas un état SAFE supposé. Le firmware 0.22.0 reste inchangé ; le diagnostic d'état interne SAFE/FAULT nécessiterait une évolution du protocole.

- Tests Python : 139/139 PASS, dont 2 nouveaux scénarios UI ; 1 avertissement de dépréciation d’une dépendance pytest. Les trois tests de garde de mode existants utilisent une description ST-Link réaliste.
- Tests C hôte : 5/5 campagnes PASS, aucun changement du firmware.
- Rendu Qt hors écran vérifié à 940×650 et à 1100×700 ; le catalogue défile si nécessaire.

## Limites
Les instruments restent des recettes séquentielles, pas des instruments continus multivoies. L'espace réel utilise les dialogues existants et n'ajoute pas de modèle de DUT, de capteurs ou de TP. Aucune nouvelle qualification électrique du banc ni activation des sorties générales. L'interface PC a été vérifiée hors écran ; la recette macOS sur matériel reste à faire.
