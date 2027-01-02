# Rapport de qualification — espace Recherche scientifique 0.44.0

**Date :** 2 janvier 2027. **Verdict :** PASS pour le périmètre logiciel testé sous Linux ; qualification native macOS/Windows encore ouverte. Aucune qualification électrique ou métrologique nouvelle.

## 1. Configuration et preuves

- Environnement Linux x86_64, Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0, Qt/PySide6 6.12.1, pytest 9.2.0.
- Suite intégrale : `QT_QPA_PLATFORM=offscreen python -m pytest -q` — **422 tests réussis, 93 sous-tests réussis, 0 échec**. 1 avertissement de dépréciation issu du plugin anyio, sans échec. Durée observée : 29,06 s.
- 22 tests Recherche (dont 18 nouveaux) dans `tests/test_research.py` et `tests/test_research_qualification.py`. Fixtures générées pour les tests, distinctes des fichiers scientifiques.
- Reproduction des deux sources : `scripts/qualify_research_sources.py`, résultat PASS. Compilation Python PASS.
- Fenêtres Qt réellement instanciées et rendues hors écran ; contrôles de lisibilité des deux études effectués à 940 × 680. Pas d'essai de rendu natif macOS ou Windows.

## 2. Tableau de qualification

| Contrôle | Résultat | Preuve / portée |
|---|---|---|
| Import XLSX | PASS | 34 couples historiques, six grandeurs, valeur relative nulle traitée séparément ; seuil, incomplétude, incertitude et fichiers vides testés |
| Import DOCX | PASS | 60 dossiers synthétiques, 30 binômes ; rejet de provenance non attestée |
| Reproductibilité | PASS | Effets ajustés post +6,408, rétention +11,341, arbitrage +6,235 ; ICC 0,8610 ; kappa 0,6667 sur matrice agrégée |
| Statut scientifique | PASS | Source synthétique explicite, mesures historiques déclarées distinctes du calcul dérivé ; version historique non attribuée |
| Agrégats | PASS | Champs inconnus, champs imbriqués, textes non autorisés, valeurs non finies et étiquettes invalides refusés en base et en export |
| Persistance | PASS | Identifiant stable, réimportation identique idempotente, registre ancien non conforme refusé ; lecture SQLite en mode read-only |
| Export | PASS | JSON/CSV/HTML cohérents, aucun écrasement d’un dossier de pack existant ; présence d’informations de traçabilité |
| Droits Desktop | PASS | Bouton enseignant, absent pour étudiant ; refus de session expirée et fermeture de la fenêtre après révocation |
| Qt | PASS Linux | Import simulant les sélecteurs natifs, affichage, grille, export et révocation ; rendu réel des deux fichiers contrôlé |
| HTTP | PASS loopback | Adresse 127.0.0.1, refus Host incorrect, clé non ASCII ou absente, redirection 303 puis cookie HttpOnly/SameSite=Strict, liens stables, POST 405, registre invalide 503, anti-cache |
| Non-régression | PASS logiciel | Suite complète 422 tests, catalogue 16 TP maintenu ; aucun changement firmware |
| macOS / Windows | À RECETTER | Procédure séparée `docs/recette_recherche_044.md` |
| Matériel et métrologie étalonnée | HORS PÉRIMÈTRE | Aucune mesure refaite ; pas de certificat ni de calcul d'incertitude combinée |
| Validation pédagogique empirique | NON ÉTABLIE | Source annexes déclarée fictive/synthétique ; provenance à confirmer avant publication |

## 3. Corrections apportées

1. Le registre acceptait des objets arbitraires. Validation stricte récursive à l'entrée, à la lecture et à l'export ; pas de texte libre ni de dossiers individuels dans le contrat des agrégats. Les anciens agrégats conformes émis par 0.43 restent lisibles.
2. Les liens Web utilisaient un index changeant lors d'un import. Ils emploient les identifiants SQLite permanents. La clé d'amorçage n'est plus insérée dans les liens de rapport.
3. L'export pouvait remplacer un pack existant. Écriture exclusive et refus avant écrasement.
4. Des actions Desktop ne revérifiaient pas toutes le droit courant. Un service d'accès enseignant contrôle chaque lecture, import et export ; un timer ferme l'affichage révoqué. Import facultatif de la matrice kappa et choix explicite de la provenance métrologique.
5. Le rapport initial affichait du JSON brut dans Qt, et les colonnes métrologiques débordaient. Présentation tabulaire scindée en résultats et traçabilité ; ICC, kappa, pilote et provenance rendus visibles.
6. La source pouvait être lue différemment pour l'analyse et son empreinte. Instantané mémoire unique pour le calcul et SHA-256, limites de taille Office. Aucune donnée individuelle n'est conservée par le module dans le registre.

## 4. Limites et suites

- Le filtrage de schéma ne constitue pas une anonymisation absolue : des agrégats rares peuvent être informatifs ; contrôler les autorisations de diffusion. Aucun document individuel n'a été ajouté au dépôt. Le code tourne sur un poste de confiance ; CLI/Web loopback sont accessibles à son propriétaire et ne fournissent pas de séparation de comptes OS. La clé d'amorçage demeure sensible.
- La recette Qt automatisée ne garantit pas la présentation ni l'installation native sur Mac/Windows. Les contrôles manuels restent nécessaires ; aucune carte STM32 n'a été manipulée.
- Les anciens enregistrements non conformes sont refusés, non effacés automatiquement. Réimporter depuis la source autorisée dans une base propre si nécessaire.
- L'import pédagogique reste spécifique aux documents synthétiques documentés ; pas d'étude future générique, ni de gestion des correcteurs distincts. L'import métrologique repose sur le statut déclaré par l'opérateur. La classification n'atteste pas que les mesures sont effectivement physiques.
- Le seuil de 0,5 % est descriptif, et le verdict métrologique reste INDETERMINATE. Le kappa n'est reproduit qu'à partir de la matrice agrégée, sans IC. La qualification ne constitue pas une preuve d'effet pédagogique.
- Passage à 0.45 : registre d'études futures, protocole et autorisations, grille verrouillée, notation A/B, troisième correcteur et audit.
