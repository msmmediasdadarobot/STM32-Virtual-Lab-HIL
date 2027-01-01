# Rapport de contrôle qualité — Application PC v0.10.0

| Contrôle | Résultat |
|---|---|
| Pré-recette physique D1 v0.9 (journal opérateur) | 120/120 ; zéro désaccord ; 5 transitions stables sur chaque entrée ; PASS |
| Suite Python complète Linux Qt offscreen | 74/74 |
| Tests C hôte | 3 campagnes PASS |
| Capture graphique | Tests de signalisation, tracé, interruption, export CSV et sélection explicite |
| Inspection visuelle | Fenêtre Qt rendue avec les données de la recette D1 ; vérification des courbes et du verdict |
| Firmware | 0.9.0-d1-input inchangé |
| Essai graphique réel sur macOS | À effectuer |

## Limites
- Le test graphique automatisé utilise un transport fictif ; le rendu contrôlé a été alimenté par le journal de la pré-recette réelle, pas par une connexion USB distante.
- Le mode de capture série est lent et irrégulier ; il ne mesure pas les fronts exacts ni les PWM rapides. Arrêt par interruption coopérative entre requêtes, non instantané.
- D1/B1 sont deux entrées de la HIL. La comparaison ne constitue pas une mesure de validation d'un programme DUT.
- Le shield et les échanges HIL–DUT restent à qualifier. Aucun code DUT livré. Aucun nouveau firmware, aucune modification du brochage ni activation des voies de laboratoire.
- Contrôle de développement séparé, non certification tierce.

## Recette graphique physique et correctif PC v0.10.1
Capture d'écran opérateur macOS : 120/120, accord 100 %, quatre transitions D1, verdict PASS. Les deux chronogrammes réels sont affichés. La commande python -m stm32_hil.ui ne lançait pas la fenêtre : le module définissait main() sans l'appeler lors de son exécution directe. Le point d'entrée __main__ est ajouté et couvert par un test subprocess Qt offscreen, qui vérifie la présence d'une fenêtre visible. La commande installée stm32-hil reste également disponible. Firmware 0.9.0 inchangé. 75 tests Python réussis en environnement Linux Qt offscreen ; lancement principal sur macOS à confirmer.

Le lancement principal sur macOS v0.10.1 est confirmé par la capture opérateur : fenêtre principale visible, mode réel diagnostic, SAFE verrouillé, port USB détecté. Le banc actif reste non qualifié.
