# Rapport indépendant de contrôle qualité — PC 0.30.0

## Périmètre
Ajout des TP13–TP16 conformément au catalogue contractuel. Les scénarios sont logiciels. Firmware 0.22.0 et couches de diagnostic réel inchangés.

## Recette opérateur antérieure
Quatre captures macOS 0.29.0 du TP11 confirment une transaction nominale (0x48, registre 0x00, 09 F6 = 2550 centièmes de degré) et une transaction volontairement en échec par NACK adresse, arrêt après l'adresse. Le NACK final du maître en lecture nominale est normal. Les captures ne valident pas un bus physique ni les autres TP09/10/12 sur macOS.

## Contrôles de la version 0.30.0
| Contrôle | Résultat |
|---|---|
| Suite Python, dont interface Qt hors écran | 245 réussis ; 0 échec ; avertissement externe de dépréciation pytest/anyio |
| Noyau C et adaptateurs hôte | 5 exécutables de test réussis |
| TP13 | erreur <0,03 cm à 10/50/100 cm ; timeout détecté |
| TP14 | 0/90/180° à 1000/1500/2000 µs ; 2,5 ms rejetée |
| TP15 | 25→50 °C ; erreur finale 0,002 °C ; dépassement 0,001 °C (arrondis) ; chauffage bloqué détecté |
| TP16 | 100/100 réponses ; maximum nominal 3 ms à espacement 37 ms ; périodes dans tolérance ; défaut 28 ms détecté |
| GUI 1280×800 | inspection des 4 profils ; tableaux et graphique PID ; titres longs parfois abrégés avec infobulle |
| État de sécurité et export | tests réussis ; aucun ajout d'accès série |

## Limites et décisions de modélisation
Le scénario ultrason utilise 343 m/s, sans météo ni multipath. Le TP14 ne simule pas un couple mécanique ni la tolérance réelle de l'actionneur ; le modèle dynamique reste dans TP06S. Le PID est une plante thermique idéale et les coefficients sont des choix pédagogiques, non identifiés sur un dispositif réel. Le TP16 ne simule pas le noyau FreeRTOS, les ISR, les changements de contexte ni les ressources partagées ; les formes d'onde du modèle et les résultats de recette proviennent du même ordonnanceur. Les résultats ne sont donc pas des mesures indépendantes d'un programme étudiant. La recette des quatre nouveaux profils sur macOS et la qualification matérielle sont en attente. Ne pas assimiler la couverture des 16 TP de référence à la qualification globale HIL.
