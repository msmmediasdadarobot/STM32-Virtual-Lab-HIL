# Protocole PC–HIL v1

Transport de diagnostic : USART2 via ST-LINK VCP, 115200 bauds, 8N1. Une trame COBS se termine par 0x00. Les champs multioctets sont little-endian.

| Champ | Octets |
|---|---:|
| Version (1) | 1 |
| Type | 1 |
| Flags (bits 0 et 1) | 2 |
| Séquence | 4 |
| Taille du payload (0–1024) | 2 |
| Horodatage en µs | 8 |
| Payload | N |
| CRC-16/CCITT-FALSE (init FFFF, poly 1021) | 2 |

Le CRC porte sur l'en-tête et le payload, avant encodage COBS. Le décodeur rejette les frames tronquées, trop longues, CRC invalides, versions et flags non reconnus. Le mot « 123456789 » donne CRC 0x29B1.

| Type | Hex | Statut |
|---|---|---|
| HELLO / CAPS | 01 / 02 | Diagnostic (JSON) |
| CONFIG / ARM / START / STOP / SET | 10–14 | STOP inhibe ; autres refusés par noyau C |
| SAMPLES / EDGES / BUS / STATUS | 20–23 | Identifiants réservés ; SAMPLES codec Python |
| ACK / NACK | 30 / 31 | Réponses de diagnostic |
| HEARTBEAT | 40 | Noyau C |

HELLO contient la version du client ; CAPS décrit le type de périphérique, le protocole et l'état de qualification. Le mode réel PC n'envoie que HELLO. Le payload SAMPLES porte channel_id (u8), format 1 (u8), count (u16), period_ns (u32) puis les codes ADC u16 (0…4095), 1 à 508 échantillons. Pas de flux d'acquisition physique actif dans ce lot.

## Extension de commande 0.2 — fixture hôte

Le cœur C hc_controller prend en charge une machine SAFE → CONFIGURED → ARMED → RUNNING et FAULT. Il est verrouillé aux fixtures logicielles (`io.fixture=true`) : le diagnostic cible conserve hil_safe, sans sorties actives.

| Commande | Payload canonique (JSON compact) |
|---|---|
| CONFIG | `{"profile":"TP06"}` (TP01 à TP08) |
| ARM | `{"confirmed":true}` |
| START / STOP / HEARTBEAT | vide |
| SET | `{"value":1500}` (S1 en mV pour TP06/07 ; G1 0/1 pour TP02/03 ; G3 en Hz pour TP05) |

La qualification fixture est distincte de la qualification physique, toujours fausse. Les profils d'observation exclusive TP01/04/08 refusent SET. STOP reste prioritaire même sans session ou avec séquence ancienne ; il ne réarme pas un défaut. Le dernier doublon exact reçoit la réponse mémorisée sans exécuter la commande ; une ancienne séquence ou un même numéro avec contenu différent est rejeté. Renouveler la session avant débordement du compteur, uniquement hors armement. Heartbeat attendu tous les 250 ms ; défaut à 1 s ou perte de qualification. Le test de temporisation utilise une horloge injectée ; pas une mesure STM32.

EDGES : deux octets channel_id, level ; time_us indique le front. SAMPLES : format v1 ci-dessus. IDs : 1=S1, 2=A1, 3=P1, 4=G1, 5=G3, 6=D1. Les fonctions d'encodage vérifient la direction du profil. Les acquisitions doivent être collectées par un pilote ; la fixture stdio ne génère aucun signal physique.

## Extension GPIO diagnostic 0.4

Sur HIL seule, HELLO avec JSON compact `{"diagnostic":"gpio_input"}` obtient CAPS standard enrichi de diagnostic_gpio=PC13 et gpio_raw=0 ou 1. Un HELLO ordinaire n’inclut pas gpio_raw. Aucune voie de laboratoire et aucune commande active ne sont autorisées ; la lecture est limitée au bouton B1. Les identifiants de trame et l’en-tête v1 sont inchangés.

## Extension LED diagnostic 0.5
Pour la HIL seule, SET avec JSON compact `{"diagnostic":"led_pulse","isolated":true}` demande une impulsion LD2/PA5 de durée fixe 500 ms. ACK corrélé contient led_raw=1 (lecture IDR) et duration_ms=500. Les autres commandes actives sont refusées, y compris ARM. CAPS déclare diagnostic_led=PA5, lab_outputs_enabled=false et physical_outputs=true durant l'impulsion. Le retour à l'état inactif est automatique par logiciel ou immédiat via STOP/FAULT. Ce canal local est également exposé sur le connecteur ; aucun matériel externe ne doit être raccordé.

## Extension PWM diagnostic 0.6
Firmware 0.6.0-pwm, diagnostic_pwm=TIM2_CH1_PA5. SET canonique : `{"diagnostic":"pwm_led","duty_pct":25,"isolated":true}` (25, 50 ou 75 seulement), durée nominale fixe 1200 ms. ACK corrélé : duty_pct, frequency_hz_nominal=1000, duration_ms=1200, registers_ok=true. CAPS physical_outputs=true pendant l'activation isolée ; qualified=false, lab_outputs_enabled=false invariants. STOP et expiration désactivent TIM2/PA5. Aucune commande de laboratoire ni ARM autorisée. HIL seule obligatoire.

## Extension ADC diagnostic 0.7
Firmware 0.7.0-adc, diagnostic_adc=ADC1_IN0_VREFINT, aucune sortie active. HELLO canonique `{"diagnostic":"adc_vrefint"}` renvoie CAPS avec adc_raw et vrefint_cal (codes 12 bits) ou adc_error=ADC_NOT_READY. La tension estimée VREF+ (mV) est calculée côté PC : 3000 × vrefint_cal/adc_raw. ARM et SET sont refusés.

## Extension DAC diagnostic 0.8
Firmware 0.8.0-dac ; diagnostic_dac=DAC1_CH1_ADC2_IN17, physical_outputs=false et lab_outputs_enabled=false. SET canonique : `{"diagnostic":"dac_loopback","dac_code":1024,"isolated":true}` (1024, 2048, 3072 uniquement). ACK contient le code envoyé, adc_raw (ADC2, 12 bits) et dac_disabled=true après la désactivation du DAC. Toute autre activation, dont ARM, est refusée. Aucun SET rejoué automatiquement. STOP reste tenté après erreur.

## Extension entrée D1 pré-recette 0.9
Firmware 0.9.0-d1-input, diagnostic_d1=PC7, diagnostic_gpio=PC13. HELLO canonique `{"diagnostic":"d1_input"}` renvoie CAPS avec d1_raw et b1_raw (0 ou 1), issus d'une lecture unique de GPIOC_IDR. Horodatage de l'en-tête exprimé en µs (résolution nominale 1 ms). Aucune sortie de laboratoire ; SET/ARM refusés. Le diagnostic PC compare les échantillons D1 à B1 pour la pré-recette locale.

## Diagnostic G1 isolé (firmware 0.13.0)
HELLO/CAPS : diagnostic_g1=PC6_PC7, g1_idle indique PC6 haute impédance et PC7 basse. SET à payload exact {"diagnostic":"g1_loopback","isolated":true} : impulsion fixe 1200 ms sur PC6, ACK avec g1_raw et d1_raw égaux à 1 seulement après lecture des deux broches. Après délai, PC6 revient en haute impédance ; STOP coupe immédiatement en fonctionnement nominal. ARM/START et tout SET général restent refusés. Ce mode exige HIL seule et boucle résistive locale ; aucune qualification de liaison DUT.

## Recette TP02 protégée (firmware 0.14.0)
HELLO avec diagnostic=d1_input fournit diagnostic_tp02=PC6_PC7, g1_idle (PC6 haute impédance), physical_outputs et d1_raw. SET exact {"diagnostic":"tp02_pulse","protected_verified":true} accepté uniquement sur cette image en état SAFE et inactif : impulsion fixe 1200 ms, ACK g1_raw=1 si lecture du pad PC6 haute. La réponse D1 est indépendante et lue avant, pendant et après via HELLO ; STOP et expiration isolent PC6. Aucun SET de boucle locale ni commande générale. Confirmation opérateur exigée, non preuve de qualification électrique.

## Diagnostic tamponné 0.16.0
HELLO diagnostic=buffer_identify renvoie CAPS diagnostic_buffer=D1_B1_1KHZ. HELLO diagnostic=buffer_start déclenche uniquement une capture locale, sortie inactive. HELLO diagnostic=buffer_status renvoie STATUS (uint8 état 0/1/2 ; uint16 little-endian nombre d'échantillons). Une fois état 2, HELLO diagnostic=buffer_next renvoie SAMPLES : uint16 index de départ, uint16 nombre, puis enregistrements uint32 temps relatif us nominal, uint8 bits (bit0 PC7, bit1 PC13), little-endian. 120 enregistrements/page, 100 pages. CRC et séquence protocole v1 ; un démarrage en cours et lecture avant achèvement refusés. Pas de retransmission implicite ni SET/ARM/START. Le diagnostic est indépendant du format historique de fronts.

### Diagnostic analogique DC (0.21.0)
CAPS annonce `diagnostic_dc: true`. SET exact `{"diagnostic":"scope_adc_dc","isolated":true}` : acquisition passive, DAC désactivé, mêmes STATUS/SAMPLES et pagination que scope_loopback. SET exact `{"diagnostic":"scope_dac_dc","isolated":true}` : DAC code 2048, ACK avec `duration_ms:8000`, retour automatique au repos par le temporisateur de sécurité et STOP prioritaire. CAPS pendant l'impulsion indique `physical_outputs:true`, puis false après désactivation. ARM/START et SET génériques restent interdits. Aucun verdict de tension physique sans mesure externe.

### Identité diagnostic universelle (0.22.0)
CAPS stable `firmware: "0.22.0-universal-diag"` avec les champs des recettes B1/D1, LD2, PWM, capture PWM, tampon, scope/DC et TP02. Les anciens formats de commandes et réponses sont conservés. Le bit `physical_outputs` indique une impulsion asynchrone active ; les captures synchrones libèrent leurs sorties avant réponse. Un SET durant le tampon renvoie `BUSY_BUFFER` sans interrompre la capture ; `buffer_start` durant une impulsion ou un défaut renvoie `BAD_STATE`. STOP désactive sorties et capture tamponnée active. Les fonctions ADC VREFINT, DAC interne et G1 local ne sont pas annoncées.

### Diagnostic universel avec état interne (0.31.0)
HELLO ordinaire, sans activation, annonce `firmware: "0.31.0-universal-status"`, `safe_state` (BOOT, SAFE ou FAULT) et `buffer_busy` (booléen). Les recettes et limites de 0.22.0 sont conservées. L'application classifie SAFE au repos lorsque les sorties sont inactives, le tampon libre, G1 au repos et les invariants de non-qualification respectés ; sinon elle refuse le lancement de recettes sur cette identité. Un état FAULT n'est pas effacé par STOP. Aucune commande générale d'armement, de réinitialisation distante ou d'activation de laboratoire n'est ajoutée. CAPS est un instantané logiciel, non une mesure électrique.
