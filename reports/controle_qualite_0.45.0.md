# Rapport de contrôle qualité — 0.45.0
Date : 2 janvier 2027. Base : commit 55e2e14a7fdffb61fd80c574461cd6021a858fb4.

## Contrôles logiciels
- Copie de développement comparée aux empreintes Git du dépôt : fichiers de code identiques avant modification, deux DOCX contractuels absents de la copie mais conservés dans le dépôt.
- Suite complète Linux/Python 3.12, Qt offscreen : 427 tests et 93 sous-tests réussis ; avertissement de dépréciation anyio. Après retouche graphique SVG : 26 tests de recherche réussis. Compilation Python réussie.
- Registre prospectif : contrôle d’accès enseignant, session révoquée, immutabilité du code et du protocole, référence d'autorisation unique, persistance des empreintes, aucune copie du document.
- Export des deux sources : JSON, CSV, HTML, SVG ; figure SVG rendue par Qt. Recette native macOS et Windows non exécutée.
- 16 TP, firmware 0.31.0, contrôle série, comptes et notes officielles maintenus.

## Sources scientifiques et preuves
Les deux articles définissent l’architecture et le protocole d’étude, sans établir l’effet pédagogique empirique. La version antérieure disponible de l’étude explicite la provenance générée/fictive. Les deux annexes individuelles et les 18 doubles corrections sont identiques dans la version actuelle ; les notes et temps du pilote coïncident, mais les réponses Oui/Non ne sont plus présentes dans le texte des cellules. L’import rapproche strictement ces tables et reprend exclusivement les réponses binaires de l’ancienne source. Double empreinte SHA-256 conservée. Une nouvelle collecte authentifiée n'est pas déduite d'une modification rédactionnelle. Aucun dossier individuel n’est publié.

| Résultat | Valeur recalculée | Portée |
|---|---:|---|
| Couples métrologiques | 34 | Mesures historiques déclarées |
| Erreur relative maximale | 0,48 % | Maximum observé, pas incertitude |
| Hors seuil indicatif 0,5 % | 0 | Conformité globale INDETERMINATE ; preuves de référence absentes sur 34 couples, instruments non spécifiés sur 5 |
| ANCOVA post | +6,408 [2,105 ; 10,711] | Synthétique |
| ANCOVA rétention | +11,341 [6,617 ; 16,065] | Synthétique, exploratoire |
| ANCOVA arbitrée | +6,235 [2,046 ; 10,423] | Synthétique |
| Interaction | −0,255 [−0,561 ; 0,051] | Synthétique |
| ICC(A,1) | 0,8610 | IC bootstrap [0,4758 ; 0,9732] ; n=18 |
| Kappa linéaire | 0,6667 | Matrice agrégée transcrite ; IC non reproductible sans notes B individuelles |
| S-CVI/Ave | 0,9333 | Recalcul de la source |
| Pilote | 63,875/100 ; 6/8 réussites | Source synthétique rapprochée |

La documentation actuelle indique un IC bootstrap ICC légèrement différent ; la graine et la méthode de reproduction sont documentées. Les résultats ne qualifient pas le logiciel 0.45.0 rétrospectivement.

## Limites et suites
- Aucun nouvel essai physique ; identifier les versions et instruments historiques, preuves d’étalonnage et de répétabilité, sources de référence indépendantes. L'artefact de référence PRO demeure à identifier.
- Le registre de protocole est un premier lot : une empreinte n’établit pas la validité institutionnelle de l'autorisation. Pas encore de collecte prospective, d’import générique ni de workflow multi-correcteurs verrouillé. Les règles d'arbitrage existantes restent disponibles au noyau.
- Les protocoles prospectifs ne sont pas exposés au Web. Le service partagé, la gestion des rôles avancés et les sessions réseau restent à développer.
- Aucun document nommé « prompt maître » n’a été identifié dans l’arbre de la branche ; le cahier des charges existant, les deux articles, la feuille de route et les instructions de continuation ont servi de cadre.
