# Contrôle qualité 0.19.0 — Recette graphique PWM

| Contrôle | Résultat |
|---|---|
| Recette physique du firmware 0.18.0 | PASS 3/3, STOP confirmé ; période 1000–1001 ticks, rapport cyclique max +0,075 point |
| Validation des calculs du rapport opérateur | Recalcul des trois mesures à partir des ticks conforme |
| Tests Python / Qt hors écran | 116/116 PASS, un avertissement d'une dépendance pytest |
| Campagnes C | 4/4 PASS ; aucun changement firmware |
| Sécurité interface | Mode réel seulement, confirmation de montage obligatoire et réinitialisée après essai ou changement de port ; fermeture et lancement bloqués pendant la recette |
| Rendu | Vérifié hors écran avec les mesures opérateur ; tableau et trois reconstructions lisibles |
| Export | Test JSON complet, y compris résultat inconclusif |
| Recette graphique réelle macOS | À réaliser |

## Limites
Uniquement recette locale résistive PA5→PA8, pas de DUT. La base de temps est nominale et partagée ; pas d'étalonnage absolu. Les chronogrammes représentent deux répétitions d'une période mesurée, pas des échantillons continus. Le firmware 0.18.0 est inchangé. Le passage à l'oscilloscope est reporté après validation de cette interface. Les tests Qt utilisent un transport fictif ; ne pas confondre réussite du rendu local et validation sur Mac.

## Rapport opérateur reçu
Le second export PWM comporte 3/3 PASS, STOP confirmé, aucune erreur. Les fréquences et rapports cycliques ont été recalculés à partir des ticks et concordent. Le format est commun à la CLI et à l’interface ; à défaut d’une capture d’écran, l’usage de l’interface macOS n’est pas établi par le seul JSON.
