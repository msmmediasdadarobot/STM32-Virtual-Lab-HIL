# STM32 Virtual Lab HIL

Laboratoire virtuel pédagogique pour deux cartes NUCLEO-L476RG : DUT (code étudiant) et HIL (interface d'acquisition et de stimulation). Application PC 0.50.0 : catalogue de 16 TP de référence, ultrason, servo, PID thermique et ordonnanceur pédagogique, acquisition DMA et communications UART/I²C/SPI modélisées, circuit RC, thermostat, encodeur A/B, atelier servomoteur, moteur DC dynamique, générateur analogique configurable en simulation, composants virtuels et espace instruments réels distinct, firmware diagnostic universel 0.31.0 (état interne SAFE/FAULT accessible en lecture seule).

[Rapport de recette physique 0.31](reports/recette_physique_universelle_031.md) · [Interface protégée TP02](docs/interface_protegee_tp02.md).

[Recette de non-régression locale](docs/recette_universelle_031.md) · [Contrôle qualité 0.32](reports/controle_qualite_0.32.md).

[Diagnostic de sécurité 0.31.0](docs/essai_universal_status_hil.md) · [Qualification HIL–DUT](docs/qualification_hil_dut.md) · [Contrôle qualité 0.31](reports/controle_qualite_0.31.md).

[Évaluation PWM hors ligne TP06/TP14](docs/evaluation_pwm_hors_ligne.md) · [Contrôle qualité 0.33](reports/controle_qualite_0.33.md).

[Évaluation ADC/DAC et démonstrations intégrées](docs/evaluation_analogique_hors_ligne.md) · [Contrôle qualité 0.34](reports/controle_qualite_0.34.md).

[Évaluation UART/I²C/SPI hors ligne](docs/evaluation_bus_hors_ligne.md) · [Contrôle qualité 0.35](reports/controle_qualite_0.35.md).

[Évaluation des TP avancés hors ligne](docs/evaluation_avancee_hors_ligne.md) · [Contrôle qualité 0.36](reports/controle_qualite_0.36.md).

[Évaluation numérique TP01–TP05](docs/evaluation_numerique_hors_ligne.md) · [Contrôle qualité 0.37](reports/controle_qualite_0.37.md).

[Gestion pédagogique locale](docs/gestion_pedagogique.md) · [Contrôle qualité 0.38](reports/controle_qualite_0.38.md) · [Contrôle qualité 0.38.1](reports/controle_qualite_0.38.1.md) · [Contrôle qualité 0.39](reports/controle_qualite_0.39.md) · [Carnet TP](docs/carnet_tp.md) · [Contrôle qualité 0.40](reports/controle_qualite_0.40.md) · [Contrôle qualité 0.41](reports/controle_qualite_0.41.md) · [Contrôle qualité 0.42](reports/controle_qualite_0.42.md).

La gestion pédagogique distingue les rapports remis, leurs notes manuelles et les évaluations HIL ; les deux relevés sont exportables séparément. Un carnet lié récupère à l’arrêt explicite les traces simulées, leurs mesures et les données de scénario ; les pièces et graphiques sont inclus dans le PDF.

## Démarrage

Python 3.11 à 3.14, environnement graphique de bureau. Sous macOS/Linux :

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[test]"
python -m stm32_hil
```

Sous Windows PowerShell :

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
.\.venv\Scripts\python.exe -m stm32_hil
```

Choisir Simulation, sélectionner un TP, armer et démarrer le banc. Modifier la consigne ou le bouton, lire les signaux et mesures, lancer la vérification de référence et exporter les données CSV. STOP termine l'expérience.

| TP | Expérience |
|---|---|
| 01 | GPIO : LED clignotante |
| 02 | GPIO : bouton et LED |
| 03 | EXTI : réponse à un front |
| 04 | Timer : signal périodique |
| 05 | Input capture : fréquence |
| 06 | PWM : moteur virtuel |
| 07 | ADC : conversion |
| 08 | DAC : génération analogique |
| 09 | DMA : acquisition ADC à deux voies |
| 10 | UART : écho |
| 11 | I²C : capteur de température |
| 12 | SPI : mémoire virtuelle |
| 13 | Ultrason : télémétrie |
| 14 | PWM : décodage servo |
| 15 | PID : régulation thermique |
| 16 | FreeRTOS : modèle d’ordonnancement |

[Guide TP13–TP16](docs/tp_avances.md) · [Contrôle qualité 0.30](reports/controle_qualite_0.30.md). Les TP avancés sont des modèles logiciels, sans exécution du code DUT ni du noyau FreeRTOS.

[Guide des TP09–TP12](docs/communications_virtuelles.md) · [Contrôle qualité 0.29](reports/controle_qualite_0.29.md). Ces quatre TP fonctionnent exclusivement en simulation ; les chronogrammes sont idéaux, sans accès aux bus physiques.

La simulation utilise des modèles de DUT de référence, non le binaire étudiant. Le mode réel propose les diagnostics HELLO/CAPS, D1, B1 tamponné et la recette TP02 dédiée sous conditions de protection. Les sorties de laboratoire sont verrouillées ; toute liaison DUT exige une interface protégée et vérifiée.

## Firmware diagnostic universel (HIL seule)

[Image 0.22.0](firmware/HIL_L476RG/images/hil_universal_diag_v0.22.0.hex) · [Recette séquentielle](docs/essai_universal_hil.md) · [Contrôle qualité](reports/controle_qualite_0.22.md). Une image pour la plupart des recettes existantes ; mode actif général et liaison DUT non qualifiés.

## Premier essai matériel (HIL seule)

Le firmware diagnostic compilé pour ARM est disponible : [image HEX](firmware/HIL_L476RG/images/hil_diagnostic_v0.3.0.hex). Suivre le [guide USB et téléversement](docs/premier_essai_hil.md) avec la HIL seule ; le mode physique actif est verrouillé.

## Essai GPIO HIL seule

Le [firmware GPIO d’entrée v0.4.0](firmware/HIL_L476RG/images/hil_gpio_input_v0.4.0.hex) permet de lire B1/PC13, sans activer les sorties de laboratoire. Suivre [le guide d’essai](docs/essai_gpio_hil.md).

## Essai de sortie isolée LD2

Le [firmware v0.5.0](firmware/HIL_L476RG/images/hil_led_pulse_v0.5.0.hex) permet trois impulsions temporisées sur LD2/PA5 ; [guide](docs/essai_led_hil.md). HIL seule obligatoire, PA5 est aussi disponible sur le connecteur : aucune DUT ni shield.

## Analyse en boîte noire

Le code DUT appartient à l’étudiant. Importer les captures JSON via **Analyser capture JSON** ; les exemples nominaux et fautifs TP01 sont dans examples/. Les verdicts sur traces TP01–TP04 sont indépendants du modèle. Voir [format et critères](docs/blackbox.md).

## Tests reproductibles

```bash
python -m pytest -q
sh scripts/test_firmware_host.sh
```

Le script C nécessite un compilateur C11 (GCC ou Clang) et un shell POSIX.

## Documentation

- [Cahier des charges contractuel](Cahier_des_charges_STM32_Virtual_Lab_HIL.docx)
- [Architecture et périmètre](docs/architecture.md)
- [Protocole PC–HIL](docs/protocol.md)
- [Brochage de conception](hardware/pinout.json)
- [Intégration du noyau firmware](firmware/HIL_L476RG/README.md)
- [Contrôle qualité v0.5 et résultat GPIO réel](reports/controle_qualite_0.5.md)
- [Contrôle qualité v0.4](reports/controle_qualite_0.4.md)
- [Recette intermédiaire HIL physique](reports/recette_HIL_v0.3.0.md)
- [Contrôle qualité de la livraison 0.3](reports/controle_qualite_0.3.md)
- [Contrôle qualité de la livraison 0.2](reports/controle_qualite_0.2.md)
- [État du projet](PROJECT_STATUS.md)
- [Rapport de contrôle qualité L0/L1](reports/controle_qualite_L0_L1.md)

- [Diagnostic PWM v0.6.0](docs/essai_pwm_hil.md), [image HEX](firmware/HIL_L476RG/images/hil_pwm_v0.6.0.hex), [contrôle qualité](reports/controle_qualite_0.6.md). HIL seule, aucun raccordement externe.

- [Diagnostic ADC VREFINT v0.7.0](docs/essai_adc_hil.md), [image HEX](firmware/HIL_L476RG/images/hil_adc_v0.7.0.hex), [contrôle qualité](reports/controle_qualite_0.7.md). HIL seule, sans sortie active.

- [Diagnostic DAC interne v0.8.0](docs/essai_dac_hil.md), [image HEX](firmware/HIL_L476RG/images/hil_dac_v0.8.0.hex), [contrôle qualité](reports/controle_qualite_0.8.md). HIL seule, sans sortie externe.

- [Pré-recette D1 PC7 v0.9.0](docs/essai_d1_hil.md), [image HEX](firmware/HIL_L476RG/images/hil_d1_v0.9.0.hex), [contrôle qualité](reports/controle_qualite_0.9.md). HIL seule ; aucun raccordement DUT avant qualification.

- [Analyseur logique réel D1](docs/analyseur_d1.md) (application PC 0.10.0, firmware HIL 0.9.0 inchangé), [rapport qualité](reports/controle_qualite_0.10.md). Lecture seule.

- [Observation DUT sur D1](docs/analyseur_d1.md) (PC 0.11.0), [préparation électrique](docs/preparation_dut_d1.md), [contrôle qualité](reports/controle_qualite_0.11.md). Firmware HIL 0.9.0 inchangé ; aucun code DUT fourni.

- [Mesures numériques sur D1](docs/analyseur_d1.md) (PC 0.12.0) : période, fréquence et rapport cyclique estimés, [recette et contrôle qualité](reports/controle_qualite_0.12.md).

- [Recette G1 locale HIL seule](docs/essai_g1_hil.md), [firmware 0.13.0](firmware/HIL_L476RG/images/hil_g1_loopback_v0.13.0.hex), [contrôle qualité](reports/controle_qualite_0.13.md). DUT déconnectée ; aucune sortie de laboratoire active en continu. Conserver le firmware 0.9.0 pour l'observation DUT habituelle.

- [TP02 — recette bidirectionnelle protégée](docs/essai_tp02_protege.md), [firmware 0.14.0](firmware/HIL_L476RG/images/hil_tp02_pulse_v0.14.0.hex), [contrôle qualité](reports/controle_qualite_0.14.md). Impulsion fixe, trois lectures de retour ; aucun autre canal activé. Ne pas relier les cartes avant validation électrique des deux voies.

- [Évaluation D1 hors ligne](docs/blackbox.md) (PC 0.15.0), [contrôle qualité](reports/controle_qualite_0.15.md) : import d'exports D1, calcul des bornes de fréquence/duty par cycle, distinction qualification lente et TP01 contractuel. Aucun accès matériel requis.

- [Capture tamponnée B1 HIL seule](docs/essai_buffered_hil.md) (0.16.0), [firmware](firmware/HIL_L476RG/images/hil_buffered_v0.16.0.hex), [rapport qualité](reports/controle_qualite_0.16.md). Diagnostic lecture seule par terminal ; aucun câblage requis.

- [Analyseur tamponné B1 graphique](docs/analyseur_buffered_hil.md) (PC 0.17.0), [contrôle qualité](reports/controle_qualite_0.17.md). Firmware 0.16.0 conservé. HIL seule, sans résistance ni DUT.

- [Recette PWM input capture locale](docs/essai_pwm_capture_hil.md) (0.18.0), [firmware](firmware/HIL_L476RG/images/hil_pwm_capture_v0.18.0.hex), [contrôle qualité](reports/controle_qualite_0.18.md). HIL seule, une résistance de 1–4,7 kΩ.

- [Recette PWM graphique](docs/analyseur_pwm_hil.md) (PC 0.19.0, firmware 0.18.0 inchangé), [contrôle qualité](reports/controle_qualite_0.19.md). HIL seule, résistance locale, pas de mesure DUT.

- [Oscilloscope analogique local](docs/essai_analog_scope_hil.md) (0.20.0), [firmware](firmware/HIL_L476RG/images/hil_analog_scope_v0.20.0.hex), [contrôle qualité](reports/controle_qualite_0.20.md). HIL seule, une résistance ; mesure ADC échantillonnée.

- [Diagnostic DC ADC/DAC séparé](docs/essai_analog_dc_hil.md) (0.21.0), [firmware](firmware/HIL_L476RG/images/hil_analog_dc_v0.21.0.hex), [contrôle qualité](reports/controle_qualite_0.21.md).

Recette physique analogique 0.21.0 : PASS sur HIL seule (ADC GND/3,3 V, DAC 1,65 V au multimètre, boucle 10 Hz et 1000/1000 points). Qualification HIL–DUT en attente.

- [Espace instruments PC 0.23.0](docs/espace_instruments.md) · [recette physique et contrôle qualité](reports/controle_qualite_0.23.md). Aucun nouveau flashage.

- [Composants virtuels PC 0.24.0](docs/composants_virtuels.md) · [rapport qualité](reports/controle_qualite_0.24.md). Aucun nouveau flashage.

- [Générateur virtuel PC 0.25.0](docs/generateur_virtuel.md) · [contrôle qualité](reports/controle_qualite_0.25.md). Aucun nouveau flashage.

- [Moteur DC virtuel PC 0.26.0](docs/moteur_dc_virtuel.md) · [contrôle qualité](reports/controle_qualite_0.26.md). Aucun nouveau flashage.

- [Encodeur et servomoteur virtuels PC 0.27.0](docs/encodeur_et_servo_virtuels.md) · [contrôle qualité](reports/controle_qualite_0.27.md). Aucun nouveau flashage.

- [Circuit RC et thermostat PC 0.28.0](docs/circuit_rc_thermostat_virtuels.md) · [contrôle qualité](reports/controle_qualite_0.28.md). Aucun nouveau flashage.

## Recherche scientifique locale

L’espace enseignant permet l’import et la consultation d’agrégats scientifiques. Un pack existant n’est jamais écrasé ; choisir un dossier distinct. La matrice kappa agrégée est facultative pour l’étude pédagogique. Le moteur est réutilisé sans accès matériel par le CLI et le Web loopback.

```bash
python -m stm32_hil.research_web
```

Ouvrir l’URL locale temporaire affichée dans le terminal ; ne pas la partager. Le serveur est en lecture seule et n’accepte pas de connexions LAN. L’URL d’amorçage établit une session locale par cookie puis redirige vers une URL sans clé. Le lancement CLI/Web est réservé au propriétaire du poste ; les droits Desktop ne constituent pas une protection contre l’accès direct aux fichiers du système.

[Recette 0.44](docs/recette_recherche_044.md) · [Rapport de qualification](reports/controle_qualite_0.44.md) · [Packs Article 1](research/article_1/README.md) · [Article 2](research/article_2/README.md) · [Matrice](docs/matrice_conformite_scientifique.md) · [Feuille de route](docs/feuille_route_hybride.md).

### Recherche prospective (0.45.0)

Dans Recherche scientifique, ouvrir **Protocoles prospectifs** pour enregistrer avant collecte un protocole local (code, domaine, SHA-256) puis référencer une autorisation. Le registre est distinct des notes officielles ; aucune donnée individuelle ni document source n’est copié. Une empreinte d’autorisation ne certifie pas sa validité. Voir [recette 0.45](docs/recette_recherche_045.md).

### Qualification matérielle 0.45.1

[Procédure H0–H3](docs/qualification_materielle_0451.md) · [Déclaration du responsable](reports/attestation_responsable_2027-01-02.md). Le préflight HELLO/CAPS est en lecture seule ; le consolidateur TP02 vérifie uniquement la cohérence des preuves. Aucun déverrouillage ni reflashage requis.

### Architecture hybride 0.50.0

[Recette Desktop + Web locale et correction scientifique](docs/recette_hybride_046.md). Depuis un autre terminal : `python -m stm32_hil.local_portal` puis ouvrir http://127.0.0.1:8766. Comptes enseignants/étudiants existants ; comptes correcteurs dédiés. Aucun contrôle matériel via le Web.

Version 0.46.1 : politique de référent compatible avec les formulaires de même origine. Après mise à jour, redémarrer le portail et ouvrir la racine / ; le changement du mot de passe temporaire reste obligatoire.

Version 0.46.2 : confirmation du nouveau mot de passe et messages de validation explicites dans le formulaire Web.

Version 0.47.0 : [portail étudiant et recette](docs/recette_portail_etudiant_047.md). Catalogue des 16 TP, séances affectées, carnets et retours existants en consultation. Simulation, rédaction et matériel restent dans Desktop.

Version 0.48.0 : [simulation Web des 16 TP](docs/recette_simulation_web_048.md) — captures indépendantes, oscilloscope, analyseur logique, scénarios nominal/défaut et CSV synthétique. Pas de pilotage physique depuis le Web.

Version 0.49.0 : [carnets numériques Web](docs/recette_carnets_web_049.md) — création et rédaction des brouillons, capture simulée vérifiable, remise verrouillée, consultation des pièces et notes manuelles Desktop.

Version 0.50.0 : [espace enseignant Web](docs/recette_enseignant_web_050.md) — suivi par séance et groupe, liste filtrée des carnets remis, consultation des pièces, correction manuelle historisée et export CSV ; registre partagé avec Desktop, sans commande matérielle. [Contrôle qualité](reports/controle_qualite_0.50.0.md).
