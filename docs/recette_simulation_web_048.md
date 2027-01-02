# NucleoLab — Simulation Web 0.48.0

Depuis le dossier du dépôt, activer l’environnement Python existant puis lancer `python -m stm32_hil.local_portal`. Se connecter en étudiant actif après changement du mot de passe temporaire. Ouvrir une séance ou le catalogue, puis **Simuler** ; les fiches disposent aussi du bouton **Expérimenter en simulation**.

Chaque exécution initialise un DUT de référence modélisé indépendant et produit une capture calculée. Saisir les paramètres et cliquer sur **Exécuter la simulation**. Les résultats du modèle et les mesures calculées sur les échantillons sont distincts. L’oscilloscope affiche les tensions du modèle ; l’analyseur logique affiche les voies numériques au seuil 1,65 V. Les traces longues sont réduites pour l’affichage avec conservation des extrema par intervalle ; si possible les fronts logiques sont conservés aux positions échantillonnées. Les valeurs absentes ne sont pas interpolées dans le CSV. L’export est une nouvelle exécution déterministe avec les mêmes paramètres soumis ; il contient tous les échantillons de la capture, la provenance SYNTHETIC, la version, le TP et la configuration JSON dans la première ligne de données. Les scénarios présentent leurs résultats et au plus 100 lignes de transactions ; le CSV exporte le signal affiché, non toutes les transactions.

## Recette logicielle opérateur
- TP01 : faire varier la fréquence et la durée.
- TP02/03 : comparer les deux états du bouton ; TP03 génère un front montant lorsque l’état final vaut 1.
- TP04/05 : modifier la fréquence ; fenêtre automatique de cinq périodes au plus.
- TP06 : modifier la tension et le couple résistant, observer le PWM et les valeurs calculées du moteur. La fenêtre PWM couvre au plus 10 ms en fin de simulation.
- TP07/08 : varier la tension et examiner la quantification.
- TP09–TP16 : comparer le scénario nominal au défaut proposé. Les durées et échantillonnages sont ceux du noyau de simulation.
- Exporter un CSV, puis déconnecter l’étudiant. Vérifier que les URL de simulation sont protégées.

La durée des expériences TP01–TP08 est limitée de 0,2 à 5 s. Les autres TP exécutent les scénarios bornés du noyau. Les résultats ne représentent pas des mesures physiques ni une exécution du firmware étudiant. La simulation ne fonctionne pas en flux continu et n’est pas enregistrée automatiquement dans le carnet. Les ateliers TP06S, TP07R et TP07T, la rédaction des carnets et tout contrôle matériel restent dans Desktop.
