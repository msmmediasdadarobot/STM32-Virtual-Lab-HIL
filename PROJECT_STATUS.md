# État de développement — application PC 0.50.0

| Sous-ensemble | État |
|---|---|
| L0 — structure du dépôt, architecture, protocole et brochage de conception | Disponible |
| L0 — shield, cartographie électrique vérifiée physiquement | Non qualifié |
| L1 — interface desktop et simulation TP01–TP08 | Disponible |
| L1 — noyau C portable, diagnostic série | Disponible sur hôte |
| L1 — machine de commande HIL et échanges Python–C | Testée sur fixture hôte |
| L1 — adaptateur HAL diagnostic | Testé avec HAL fictif |
| L1 — image ARM Cortex-M4 diagnostic | Compilée, contrôle statique et émulation réussis |
| L1 — téléversement et essai VCP physique | HELLO/CAPS validé sur macOS (preuve opérateur) |
| L1 — stabilité USB sur 100 dialogues | PASS, 100/100 sur macOS (v0.3.0) |
| L1 — entrée GPIO B1/PC13 isolée | PASS réel, 200/200 et 26 transitions stables (v0.4.0) |
| L1 — sortie GPIO LD2/PA5 isolée | v0.5.0 : 3/3 ACK et IDR, STOP confirmé ; observation visuelle à confirmer |
| L1 — PWM TIM2/PA5 isolé | v0.6.0 : 3/3 ACK, variation LED observée, STOP confirmé ; forme d’onde non mesurée |
| L1 — ADC interne VREFINT | v0.7.0 : PASS 20/20 sur carte, VREF+ estimée 3,31568 V |
| L1 — DAC interne / ADC2 | v0.8.0 : PASS réel 3/3, erreur max 5 codes |
| L1 — entrée D1 PC7 | v0.9.0 : PASS 120/120, accord 100 %, 5 transitions stables |
| L1 — analyseur logique réel D1 | v0.10.0 : essai macOS PASS ; lancement principal 0.10.1 confirmé |
| L1 — observation DUT sur D1 sans référence B1 | v0.11.0 : observation réelle réussie (240/240, 10 transitions stables) ; qualification électrique complète en attente |
| L1 — mesures numériques D1 | v0.12.0 : estimations automatiques validées sur Mac (240/240) |
| L1 — génération G1 locale | v0.13.0 : recette locale HIL PASS 3/3 ; STOP confirmé |
| L1 — TP02 bidirectionnel à impulsion unique | v0.14.0 : firmware et interface disponibles ; recette réelle en attente de protection vérifiée |
| L1 — firmware actif, validation sur cartes | À réaliser |
| Validation en boîte noire TP01–TP04 sur capture importée | Disponible |
| Validation conditionnelle D1 échantillonnée hors ligne | v0.15.0 : module et interface ; qualification lente compatible, export opérateur confirmé |
| L1 — capture autonome tamponnée | v0.16.0 : 12 000 échantillons, 1 kHz nominal ; PASS réel (12 000/12 000, 1 000 éch./s sur base interne, 33 transitions stables, écarts 999–1 001 µs) |
| L1 — analyseur graphique tamponné B1 | v0.17.0 : application PC, firmware 0.16.0 inchangé ; PASS graphique réel macOS, 52 transitions stables, CSV/JSON identiques et recalcul conforme |
| L1 — mesure PWM par timer matériel | v0.18.0 : PASS physique 3/3, 999,001–1 000 Hz nominal, erreur max 0,075 point, STOP confirmé |
| L1 — interface graphique PWM | v0.19.0 PC, firmware 0.18.0 inchangé ; rapport opérateur conforme ; affichage réel macOS non confirmé par capture d’écran |
| L1 — oscilloscope analogique | v0.20.0 : buffer ADC 1000 points et GUI locale, acquisition ADC réelle 1000/1000, timing et STOP conformes ; signal local initial FAIL (50 Hz, saturation), recette réussie en 0.21.0 |
| L1 — métriques analogiques | v0.20.1 PC : Vpp brut corrigé, médianes séparées, suspicion d’interférence secteur ; firmware inchangé |
| L1 — diagnostic DC analogique | v0.21.0 : ADC externe GND/3,3 V et DAC statique 1,65 V validés physiquement ; boucle analogique PASS, 1000/1000 points, 10 Hz nominal, STOP confirmé |
| L1 — consolidation diagnostic universel | v0.22.0 : GPIO, LED, PWM, tampon, analogique/DC et TP02 protégé ; recettes locales principales PASS (LED, B1, PWM, ADC/DAC), y compris B1 → PWM → B1 ; qualification HIL–DUT en attente |
| L1 — espace instruments réel | v0.23.0 PC : catalogue des instruments, sélection explicite en cas de ports multiples, simulation séparée ; firmware 0.22.0 inchangé |
| L1 — composants virtuels | v0.24.0 : LED, poussoir momentané, potentiomètre, indicateurs ADC/DAC, fréquence et PWM en simulation TP01–TP08. Aucun accès matériel. |
| L1 — générateur analogique virtuel | v0.25.0 : DC, sinus, triangle, carré, rampe, amplitude et fréquence, rapport carré configurable, historique de réglages ; simulation TP06/TP07 uniquement ; sinus TP07 confirmé sur macOS par capture opérateur |
| L2 — moteur DC dynamique moyenné | v0.26.0 : simulation TP06, vitesse, courant, charge, courbe et CSV ; recette visuelle macOS conforme (1061,03 tr/min et 0,778 A sous 20 mN·m) ; aucun accès matériel |
| L2 — encodeur et servomoteur virtuels | v0.27.0 : encodeur A/B sur TP06 et atelier complémentaire TP06S, simulation uniquement ; recettes visuelles macOS conformes |
| L2 — RC et thermostat virtuels | v0.28.0 : TP07R et TP07T, dynamique et retour ADC avec thermostat de référence, simulation seulement ; thermostat à 45 °C et régime final RC 0,20 V observés sur macOS, transitoire RC à confirmer |
| L2 — TP09–TP12, DMA et bus virtuels | v0.29.0 : modèles déterministes, transactions, traces, export et injection de défauts ; simulation uniquement, TP11 nominal et NACK à l’adresse confirmés visuellement sur macOS ; TP09/10/12 à confirmer sur macOS |
| L2 — TP13–TP16 | v0.30.0 : ultrason, décodage servo, PID thermique, ordonnanceur pédagogique ; 16 TP principaux et 3 ateliers en simulation. TP15 nominal et chauffage désactivé confirmés visuellement sur macOS ; TP13/14/16 à confirmer. |
| L1 — état interne du diagnostic universel | v0.31.0 : SAFE/FAULT et occupation exposés, contrôle PC avant recettes, essais logiciels et compilation ARM réalisés ; HELLO et SAFE_IDLE confirmés sur carte macOS par l’opérateur ; non-régression locale B1/PWM/analogique confirmée par l’opérateur. |
| L1 — consolidation des rapports de non-régression | v0.32.0 PC : vérification hors ligne de six rapports locaux 0.31.0, mesures recalculées ; campagne physique locale 6/6 PASS, verdict PASS_LOCAL_REPORTS communiqué. |
| L2 — évaluation PWM hors ligne TP06/TP14 | v0.33.0 PC : campagnes de fronts importées, tolérances et incertitude, verdicts par cycle et consigne, export JSON ; tests unitaires et exemples synthétiques. Quatre scénarios synthétiques confirmés visuellement sur macOS par l’opérateur ; colonnes tronquées constatées. |
| L2 — évaluation analogique hors ligne et démonstrations | v0.34.0 PC : TP07/TP08, 8 campagnes intégrées TP06/07/08/14, tableaux de détail et courbes ; recettes graphiques TP06/TP07/TP14 nominal et défaut, TP08 nominal confirmées par l’opérateur sur macOS ; défaut TP08 à confirmer. |
| L2 — évaluation des communications hors ligne | v0.35.0 PC : TP10/TP11/TP12, 14 démonstrations intégrées, comparaison des symboles, filtre des défauts, bandes PWM/analogique et erreur maximale analogique ; huit rapports synthétiques TP10/11/12/14 vérifiés, autres essais confirmés par l’opérateur. |
| L2 — évaluation avancée hors ligne | v0.36.0 PC : TP09/13/15/16, 22 démonstrations intégrées, vérification des blocs, durées, réponses thermiques et horodatages ; huit rapports synthétiques opérateur vérifiés. |
| L2 — évaluation numérique hors ligne | v0.37.0 PC : TP01–TP05, chronogrammes et verdicts par cycle/stimulus ; 32 démonstrations pour les 16 TP principaux ; dix rapports opérateur TP01–TP05 vérifiés. |
| L3 — registre pédagogique local | v0.38.0 PC : étudiants, sessions, historique des tentatives, revue manuelle et notes, CSV/PDF ; essais du moteur réussis, recette graphique et PDF à effectuer. |
| L3 — formulaires pédagogiques | v0.38.1 PC : enregistrement avant fermeture, validation visible, sélection et actualisation immédiates ; ajout de deux étudiants confirmé visuellement sur macOS ; persistance et sessions à confirmer. |
| L3 — gestion collective et suivi pédagogique | v0.39.0 PC : import CSV/XLSX, archivage, filtres, 16 fiches, relevé descriptif par TP ; import de deux étudiants et affichage du suivi et de la fiche TP01 confirmés sur macOS. |
| L3 — carnet de TP local | v0.42.0 PC : brouillons, parcours guidé, accès à la simulation, remise verrouillée, onglet Rapports remis, correction manuelle historisée, captures de simulation et pièces images, PDF illustré, suivi indépendant du HIL ; recette graphique 0.42 à effectuer. |
| L4 — recherche scientifique | 0.44 : recette logicielle automatisée Linux/Qt, imports et calculs reproduits, validation stricte des agrégats, droits Desktop, export sans écrasement et Web loopback en lecture seule ; recette native macOS/Windows à effectuer. |
| L4 — recherche prospective | 0.45.0 : registre local des protocoles immuables et références d’autorisation, rapprochement des deux sources pédagogiques, figure vectorielle agrégée ; workflow multi-correcteurs disponible en 0.46.0 ; import générique à venir. |
| Qualification matérielle actuelle | 0.45.1 : protocole H0–H3, préflight SAFE_IDLE et revue TP02 ; H0 opérateur à effectuer ; sorties générales verrouillées. |
| L4 — double correction / hybride | 0.46.0 : 3 comptes correcteurs distincts, cotations verrouillées /100, consensus et médiane, audit/agrégats ; portail partagé, rôles et accès LAN TLS explicite (pilote). Pas de commande HIL Web. |
| L2 et suivants — qualification des liaisons, mode HIL général, distribution | À développer |

Les critères et résultats de contrôle sont dans le rapport indépendant. Les deux documents Word contractuels restent au dépôt.

[Matrice scientifique](docs/matrice_conformite_scientifique.md) · [Feuille de route hybride](docs/feuille_route_hybride.md) · [Contrôle qualité 0.43](reports/controle_qualite_0.43.md).

[Qualification 0.44](reports/controle_qualite_0.44.md) · [Procédure de recette locale](docs/recette_recherche_044.md).

[Correctif de synchronisation et lancement 0.44.1](reports/controle_qualite_0.44.1.md).

[Contrôle qualité 0.45.0](reports/controle_qualite_0.45.0.md) · [Recette](docs/recette_recherche_045.md).

[Qualification matérielle 0.45.1](docs/qualification_materielle_0451.md) · [Contrôle qualité](reports/controle_qualite_0.45.1.md).

[Recette hybride 0.46.0](docs/recette_hybride_046.md) · [Contrôle qualité](reports/controle_qualite_0.46.0.md).

**0.46.1 —** Correctif ciblé des formulaires Web natifs (origine exacte strictement vérifiée). Aucune modification des données, du firmware ni du catalogue de TP.

**0.46.2 —** Formulaire Web de changement de mot de passe : confirmation, messages de validation et protections existantes conservées.

**0.47.0 —** Portail étudiant : tableau de bord, catalogue issu du noyau commun, 16 fiches, séances filtrées par groupe et consultation des carnets personnels avec notes et retours. Navigation Web en lecture seule ; simulation, édition/remise et commande matérielle Web restent à développer. [Recette](docs/recette_portail_etudiant_047.md).

**0.48.0 —** Simulation Web des 16 TP de référence par captures indépendantes avec le moteur commun ; paramètres, scénarios, tracés, mesures d’échantillons et CSV synthétique. Aucune exécution du firmware étudiant ni commande matérielle ; ateliers supplémentaires conservés dans Desktop.

**0.49.0 —** Carnets Web partagés avec Desktop : création par séance, rédaction, révisions, remise, pièces simulées avec provenance et empreinte, consultation et téléchargement ; correction manuelle via Desktop.

**0.50.0 —** Espace enseignant Web : tableau de bord, suivi des séances et groupes, remises individuelles, consultation des preuves, corrections manuelles historisées et relevé CSV filtré dans les services communs. Brouillons privés ; registre de recherche et notes HIL distincts. [Recette](docs/recette_enseignant_web_050.md) · [Contrôle qualité](reports/controle_qualite_0.50.0.md).
