# Rapport de contrôle qualité — PC 0.15.0

## Contrôles réalisés

| Contrôle | Résultat |
|---|---|
| Suite Python Qt offscreen | 99/99 réussis ; avertissement de dépréciation dépendance pytest |
| Cas synthétiques | Référence nominale à acquisition rapide, fréquence et duty fautifs détectés, acquisition lente inconclusive |
| Intégrité | Captures interrompues, constantes, identification incorrecte, timestamps non croissants traités ; métriques pré-calculées ignorées |
| Interface | Sélection de référence et tableau de cycles testés Qt offscreen |
| Analyse export réel D1 | 240/240, quatre cycles complets ; qualification lente COMPATIBLE conditionnellement |
| TP01 contractuel sur le même export | INCONCLUSIF (4/10 cycles, capture de qualification à 0,25 Hz non TP01 à 1 Hz) |
| Firmware | Aucun changement ; aucun accès matériel pour le module |
| TP02 | Recette matérielle différée, protections en attente |

### Résultats sur capture réelle (agrégats uniquement)
Les bornes par cycle observé sont les suivantes (valeurs arrondies pour affichage) :

| Cycle | Fréquence bornée (Hz) | Rapport cyclique borné (%) |
|---|---|---|
| 1 | 0,24540–0,25562 | 47,86–52,00 |
| 2 | 0,24456–0,25484 | 47,90–52,06 |
| 3 | 0,24432–0,25478 | 47,89–52,11 |
| 4 | 0,24468–0,25517 | 47,81–52,04 |

Tolérances qualification : 0,2375–0,2625 Hz et 45–55 %. Calcul à partir des données fournies, non des métriques incorporées.

## Limites
Les intervalles reposent sur les transitions observées, sans détection garantie des fronts entre échantillons ni étalonnage d'horloge. Le statut COMPATIBLE est conditionnel et ne remplace pas un verdict d'évaluation de code. La référence à 1 Hz peut exiger une acquisition plus rapide que les 12 éch./s actuels. Interface graphique nouvelle à confirmer sur macOS. Aucun code DUT livré. Rapport distinct de contrôle de développement, non certification tierce.

## Confirmation opérateur
Le fichier evaluation_d1.json contient la référence qualification, 240 échantillons, 4 cycles et le statut COMPATIBLE, avec les mêmes bornes que le recalcul local. Origine non authentifiée ; résultat cohérent. Interface et export fonctionnel confirmés par l'opérateur.
