# Article 1 — Reproductibilité métrologique

Depuis la racine du dépôt, installer le projet puis exécuter :

    python -m stm32_hil.research_cli metrology /chemin/NucleoLab_Mesures_metrologiques.xlsx ./article1_results

Le programme lit seulement les deux colonnes référence/HIL des six feuilles et recalcule biais, RMSE, erreur relative maximale et effectifs à partir des valeurs, sans utiliser les formules de synthèse. La sortie contient un JSON agrégé, un tableau CSV et un rapport HTML et figure SVG autonome avec comparaison graphique. La référence nulle n'a pas d'erreur relative. Le rapport cyclique utilise les points de pourcentage pour les écarts signés. Les mesures restent des mesures historiques déclarées ; l'absence de chaîne de traçabilité interdit une affirmation d'incertitude globale.

La reproduction complète de l'article requiert en plus l'artefact de référence PRO exact (code, graine, tests de corruption et traces), la version matérielle et les preuves d'étalonnage ; ne pas substituer le firmware courant à cet artefact. Les données brutes de campagne restent externes au dépôt.
