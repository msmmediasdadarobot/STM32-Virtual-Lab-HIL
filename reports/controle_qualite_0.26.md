# Rapport de contrôle qualité — Application PC 0.26.0

## Recette opérateur 0.25.0
La capture macOS TP07 indique 1,50 V de décalage, amplitude 0,50 V, sinus 1 Hz, extrêmes graphiques proches de 1 et 2 V, moyenne 1,50 V et RMS 1,54 V. Ces valeurs correspondent à 1,5 ± 0,5 V et RMS théorique √(1,5² + 0,5²/2) = 1,541 V. Le code instantané 2226 donne 1,794 V sur l'échelle de référence 3,3 V. Recette visuelle conforme ; aucune mesure physique. Le rapport cyclique au seuil 1,65 V affiché précédemment pour un sinus est supprimé pour les voies analogiques dans 0.26.0.

## Vérifications
- Équilibre calculé à 50 % : 1273,24 tr/min à vide ; 1061,03 tr/min sous 20 mN·m. Courants 0,333 A puis 0,778 A.
- Dix nouveaux cas automatisés : équilibre analytique, charge, inertie, arrêt/réarmement, sinus, historique, entrées invalides, butée, interface et export moteur.
- 172 tests Python ; cinq campagnes C (firmware inchangé). Un avertissement de dépréciation dépendance pytest.
- Rendu Qt hors écran : courbe de montée en vitesse puis perturbation de charge, panneau latéral défilable aux dimensions 1280×800 et 940×650.
- Aucun changement du protocole, des images firmware, des broches ou du verrou de qualification réel.

## Limites
Paramètres moteur choisis pour démonstration, à identifier expérimentalement avant toute recherche quantitative. Modèle moyen, sans ondulation PWM, sans pont réel, sans thermique, sans couple d'entraînement inverse. Pas de retour capteur virtuel vers DUT réelle. Historique borné aux 4001 derniers points d'avancement ; pas d'horloge temps réel garantie. La nouvelle interface reste à vérifier sur le Mac de l'opérateur. Les contrôles effectués ne constituent pas une qualification électrique.
