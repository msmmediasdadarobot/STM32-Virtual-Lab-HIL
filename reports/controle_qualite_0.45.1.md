# Rapport de contrôle qualité — NucleoLab HIL 0.45.1
Date : 2 janvier 2027. Base Git : 9f29f1ae6a3c10f84338cfdd09e61c975296ce66.

## Travaux et vérification
- Suite de tests Linux/Python 3.12/Qt hors écran : 440 tests et 93 sous-tests réussis, aucun échec ; avertissement de dépréciation anyio. Compilation Python réussie.
- Nouveau module : préflight de trois échanges HELLO/CAPS en lecture seule ; refuse zéro ou plusieurs ports en mode auto, firmware/état incohérent et sortie active. Identité USB via empreinte du numéro de série ST-LINK, sans exposition du numéro en clair.
- Rapports TP02 enrichis avec version PC, port, horodatages et confirmation opérateur ; séquence de commandes existante inchangée. Revue hors ligne avec vérification des observations, STOP, état SAFE_IDLE final, identité USB, chronologie, référence du dossier de protections ; verdict de cohérence seulement. Pas de certification du câblage, pas de déverrouillage.
- Inventaire physique du poste d'exécution : aucun port USB ST accessible ; essai H0 volontairement exécuté et retourné INCONCLUSIF. Aucune activation et aucune nouvelle mesure matérielle réalisée ici.
- Firmware 0.31.0 inchangé, 16 TP et fonctions pédagogiques conservés. L'image native macOS 0.45.0 a été communiquée par le responsable ; la recette native 0.45.1 reste à réaliser.
- Atelier scientifique : attestation historique reçue et consignée séparément ; les anciennes données et leur taxonomie calculée restent inchangées pour préserver la piste d'audit et la mention contradictoire de provenance. Confidentialité conservée. Les données brutes de l'étude ne sont pas ajoutées au dépôt.
- Les deux documents contractuels ne sont pas présents dans la copie de travail, mais conservés dans l'arbre Git distant.

## Limites
Le préflight confirme l'état annoncé par le firmware, pas un état électrique mesuré. Un résultat PASS_TP02_REPORTS ne prouve ni l'authenticité des fichiers, ni la sécurité de l'interface, ni la conformité générale du DUT. Les vérifications électriques doivent être documentées par le responsable. L'identification USB peut manquer suivant le pilote ; dans ce cas la revue reste inconclusive. Aucun essai de puissance, aucune activation générale et aucun contournement des protections.

## Suite
L'opérateur effectue H0 (HIL seule) sur son ordinateur, envoie H0_initial.json, puis fournit le dossier électrique existant ou les preuves correspondantes avant H2. Le workflow de double correction verrouillée reste planifié ; la qualification matérielle est prioritaire.
