# Article 2 — Reproductibilité pédagogique

Depuis la racine du dépôt, installer le projet puis exécuter :

    python -m stm32_hil.research_cli pedagogy /chemin/NucleoLab_Etude_Complete.docx ./article2_results --kappa-matrix research/article_2/kappa_figure8.json

La matrice de la figure 8 est transcrite au niveau agrégé (lignes A, colonnes B ; catégories N0–N3). Les données individuelles de l'annexe ne sont pas distribuées et restent dans le document local. La version antérieure du document indique qu’elles ont été générées informatiquement et sont fictives. La version actuelle conserve les mêmes données individuelles et doubles corrections. Pour importer cette version, fournir en plus la version antérieure explicitement synthétique :

    python -m stm32_hil.research_cli pedagogy /chemin/etude_actuelle.docx ./article2_results --synthetic-reference /chemin/etude_anterieure.docx --kappa-matrix research/article_2/kappa_figure8.json

Les deux empreintes sont conservées. Les annexes, doubles corrections, experts et scores du pilote doivent correspondre ; les valeurs binaires du pilote non présentes en texte sont reprises de la référence uniquement. La figure SVG affiche les effets ajustés et IC à 95 %. La reproduction teste le calcul, pas l'effet réel d'une intervention.

Méthodes : OLS ANCOVA post, rétention et sensibilité arbitrée, correction CR1 par binôme, Student à G−1 degrés de liberté ; interaction groupe × prétest ; ICC(A,1) et bootstrap 5 000 tirages de binômes avec graine 4762026 ; kappa à pondération linéaire sur matrice agrégée ; I-CVI et pilote descriptif.

Le bootstrap du kappa nécessite les notes diagnostic individuelles de B et leur binôme ; il n'est pas reproduit par la seule matrice. Autorisations, versions historiques, données réellement collectées et protocole daté doivent être confirmés avant toute publication empirique.
