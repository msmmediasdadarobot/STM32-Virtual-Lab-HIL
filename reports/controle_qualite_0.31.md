# Rapport de contrôle qualité — 0.31.0

## Recette TP15 observée sur macOS (application 0.30.0)

Les captures opérateur montrent, à 60 s simulées, consigne 50 °C, erreur finale 0,002 °C et dépassement 0,001 °C (PASS). Avec chauffage volontairement désactivé, température 25 °C, erreur 25 °C, commande nulle et FAIL : détection attendue. Les captures ne valident ni une carte DUT réelle ni une régulation physique.

## Régression et image ARM

- 258 tests Python réussis (un avertissement de dépréciation du plugin pytest).
- Six exécutables C hôtes réussis, dont variantes de CAPS historique et nouvelle, état FAULT persistant après STOP.
- Image ARM construite et contrôle statique Intel HEX réussi : 16 216 octets binaires.
- SHA-256 du binaire : `6bd6569c918376d59c178e7b59180d42b9f84ea723908bfc6a30f4d9e4d3be76`.
- SHA-256 du fichier HEX : `67f7778325eeba0d935cc368aaf3ea8cc8f725073cf4c98b568adc2686085caf`.

## Limites

La campagne initiale ne comprenait pas d’essai physique ni d’émulation cible. Validation ultérieure opérateur sur macOS : HELLO/CAPS 0.31.0-universal-status, SAFE_IDLE, SAFE, buffer_busy=false, physical_outputs=false, g1_idle=true, qualified=false et lab_outputs_enabled=false. Les fonctions instrumentales de cette image restent à éprouver.
Le statut interne n'est ni une mesure de tension ni une preuve d'isolation. Les
anciens firmwares ne publient pas ces champs et restent compatibles avec leurs
recettes historiques. ARM/START et les sorties générales restent verrouillés ;
aucune qualification HIL–DUT nouvelle n'est revendiquée. Les preuves visuelles
des TP13, TP14 et TP16 sur macOS restent à recueillir.
