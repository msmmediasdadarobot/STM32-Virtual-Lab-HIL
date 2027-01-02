# Recette Recherche scientifique — NucleoLab 0.44.0

## Préparation

Dans le dépôt synchronisé, activer l'environnement virtuel et installer le projet avec ses dépendances de test.

```bash
python -m pip install -e ".[test]"
python -m pytest -q
python -m stm32_hil
```

La recette ne nécessite ni carte HIL ni connexion réseau autre que l’installation des dépendances. Utiliser des copies locales autorisées des sources scientifiques ; conserver les fichiers individuels hors dépôt.

## Recette native Desktop (macOS et Windows)

1. Se connecter avec un compte enseignant, ouvrir Recherche scientifique.
2. Importer le classeur XLSX historique en choisissant « Mesures historiques déclarées ». Contrôler les 34 couples de mesures, l'erreur maximale de 0,48 % et la conformité globale INDETERMINATE.
3. Importer le document DOCX synthétique et, facultativement, la matrice agrégée JSON `research/article_2/kappa_figure8.json`. Vérifier 60 dossiers / 30 binômes et les effets ajustés. L'avertissement synthétique reste visible ; sans matrice, le kappa non reproduit est explicite.
4. Afficher la grille, sélectionner chaque étude, exporter dans un dossier vide. Contrôler le JSON, le CSV et le HTML. Réessayer dans le même dossier : refus sans modification des fichiers.
5. Réimporter la même analyse : une seule entrée correspondante doit être présente. Fermer puis rouvrir Recherche : les agrégats persistent.
6. Se connecter avec un compte étudiant : aucun bouton Recherche scientifique, accès refusé.
7. Vérifier le fonctionnement des 16 TP habituels ; aucun matériel ne doit être sollicité par Recherche.

## Web local

```bash
python -m stm32_hil.research_web
```

Ouvrir l'URL affichée dans le terminal. Elle redirige vers la page locale après ouverture d’une session par cookie. Cliquer sur une étude. Ouvrir une fenêtre privée sans clé : HTTP 403. Aucun accès LAN ni commande de matériel. Arrêter le processus par Ctrl+C. Ne jamais partager la clé d’amorçage.

## Reproduction des résultats historiques

```bash
python -m scripts.qualify_research_sources /chemin/NucleoLab_Mesures_metrologiques.xlsx /chemin/NucleoLab_Etude_Complete.docx --kappa-matrix research/article_2/kappa_figure8.json
```

Les sources ne sont pas copiées dans Git. Le script compare les agrégats à la référence de calcul 0.43, sans publier les dossiers individuels.

## Critères

Le procès-verbal local doit consigner date, OS, version Python, version de l'application, résultat de chaque étape et anomalies éventuelles. Ne pas assimiler la recette logicielle à une qualification métrologique, à une validation pédagogique empirique ou à une certification de sécurité.
