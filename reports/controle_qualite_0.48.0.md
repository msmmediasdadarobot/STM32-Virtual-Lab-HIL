# Contrôle qualité — simulation Web 0.48.0

## Périmètre
Le portail utilise directement Simulation et les campagnes déterministes du noyau existant pour les 16 TP de référence. Paramètres validés, captures indépendantes bornées, générateur virtuel TP06/TP07, charge moteur TP06, scénarios nominal/défaut TP09–TP16, oscilloscope, analyseur logique, mesures échantillonnées, export CSV explicitement SYNTHETIC. Le GET ne lance aucune expérience. Le POST exige identité étudiante active, mot de passe changé, Host/Origin et CSRF valides. Aucun état expérimental partagé, aucune écriture pédagogique ni commande matérielle dans ce lot.

## Contrôle logiciel
Suite complète Linux Qt offscreen : **486 tests réussis, 93 sous-tests réussis, 1 test navigateur ignoré**, 1 avertissement de dépréciation tiers pytest/anyio. 36 nouveaux cas unitaires paramétrés ; test HTTP étudiant étendu. Les scénarios nominaux des 16 TP et les huit défauts sont exercés sur modèles synthétiques, validation bornes et valeurs non finies, échantillons CSV, conservation des impulsions, PWM et EXTI, indépendance des essais, contrôles rôle/CSRF et verrou temporaire. Test navigateur enrichi mais non exécuté faute de Chromium exécutable. Recette native Chrome/macOS et Windows encore nécessaire.

## Limites
Captures bornées par requête, sans acquisition Web continue. Les courbes longues sont réduites pour l’affichage ; le CSV contient les échantillons de la capture, pas la campagne de transactions exhaustive. Aucune émulation du code étudiant. Ateliers TP06S/TP07R/TP07T et fonctions existantes Desktop préservés, pas portés au Web dans ce lot. Pas de carnet Web éditable ou de réservation ; charge LAN réelle non qualifiée. Les résultats de simulation ne sont pas des résultats métrologiques. Aucune base, firmware, donnée scientifique historique ou expérience physique modifiée. Aucune nouvelle mesure physique ou étude pédagogique n’a été demandée ou effectuée. Feuille de route et matrice adaptées.
