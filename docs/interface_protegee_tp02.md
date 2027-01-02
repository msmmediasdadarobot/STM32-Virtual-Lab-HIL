# Interface numérique protégée — TP02

## Architecture cible

Deux voies unidirectionnelles à 3,3 V : G1 HIL PC6 vers DUT PC6, D1 DUT PC7 vers HIL PC7. Candidat de conception : isolateur numérique ISO7721F (une voie dans chaque sens, état de repli bas lors de la perte du signal ou de l'alimentation d'entrée). Alimentation locale de chaque côté, découplage de 100 nF par côté selon la fiche technique. Résistances série de 1 kΩ aux deux sorties de l'interface et résistances de rappel bas aux entrées (valeurs et niveaux à vérifier sur le schéma réel). Les rappels sont notamment nécessaires pour éviter une entrée flottante lorsque G1 est libérée. Un support d'adaptation ou module de brochage documenté est nécessaire.

Ne pas relier les rails 3,3 V ou 5 V des deux cartes. Chaque côté est référencé à sa propre carte. Les deux ports USB du même ordinateur peuvent établir une liaison de masse externe : ne pas revendiquer d'isolation galvanique complète du banc. La protection vise les signaux logiques basse tension, pas le secteur ni les charges de puissance. Une résistance seule ne qualifie pas une voie. Ce document fixe des exigences de conception et de recette ; il n'autorise pas le câblage avant validation du schéma exact et des références matérielles.

## Contrôles à réaliser

| Contrôle | Critère de recette |
|---|---|
| Identification | Composant, suffixe F, boîtier/module et schéma exacts identifiés ; brochage NUCLEO vérifié selon les révisions |
| Contrôle passif | Hors tension, absence de pont entre alimentations, absence de court-circuit, vérification des valeurs série et rappels |
| Alimentations locales | Tensions côté HIL et DUT contrôlées séparément ; aucun dépassement des limites des composants |
| États statiques | Mesure des niveaux bas et haut dans chaque sens ; comparaison aux seuils garantis des récepteurs |
| Perte d'alimentation | Essais contrôlés séparément pour chaque côté, mesure de tension parasite et vérification du repli ; aucune injection vers une carte non alimentée |
| Repos et reset | G1 libérée côté HIL, entrée DUT basse ; états définis au démarrage, au reset et à la déconnexion, absence d'activation intempestive |
| Conflits | Vérification par analyse de schéma et limites de courant des résistances et composants ; ne pas provoquer de court-circuit volontaire |
| Transitoires | Mesures avec instrumentation adaptée, y compris démarrage et extinction ; multimètre seul insuffisant |
| Recette TP02 | Si les deux voies sont qualifiées, recette dédiée du firmware 0.31.0, signal 0 → 1 → 0 observé et STOP confirmé |

La validation de ces critères exige des mesures documentées et un examen du schéma de l'interface réelle. Aucun déverrouillage des sorties générales. Le programme DUT reste celui de l'étudiant.

Référence : Texas Instruments, ISO772x, SLLSEP3G, révision mai 2024, https://www.ti.com/lit/ds/symlink/iso7721.pdf (caractéristiques, modes fonctionnels, exigences de conception).
