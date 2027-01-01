# Rapport de contrôle qualité — HIL v0.5.0, sortie GPIO isolée

Date : 1 janvier 2027.

## Résultat physique de la version précédente
Preuve de l'opérateur macOS : firmware 0.4.0-gpio-input, status hil_gpio_input_ok, 200/200 échanges, erreur null, 27 transitions brutes et 26 stables, verdict PASS. Temps aller-retour moyen 24,050 ms, min 23,660 ms, max 24,787 ms. Le rapport v0.4 contient le complément. Ce résultat confirme PC13/B1 ; il ne qualifie pas les entrées externes.

## Contrôle de la nouvelle livraison

| Contrôle | Résultat |
|---|---|
| Python Linux / Qt offscreen | 51/51 tests réussis (2,05 s) |
| C hôte | 3 campagnes PASS ; assertion de l'expiration 500 ms, STOP, refus pendant impulsion et défaut IDR |
| Compilation ARM | Zig 0.15.2, Cortex-M4, ELF/HEX |
| HEX | 4448 octets flash, contrôle checksum, adresses, vecteurs PASS |
| Reproductibilité | HEX identiques dans deux répertoires |
| Unicorn | Écritures PA5 MODER/BSRR, lecture IDR simulée, CAPS actif/inactif, STOP libère PA5, ARM NACK |
| Test PC | 3 impulsions, état déclaré inactif, STOP dans finally ; erreur si état actif persistant |
| Test réel PA5/LD2 v0.5 | À exécuter |

SHA256 HEX : 17e63ed61179bb360af38309bcb14d3f3b306f975bb0209e8245afe4c1e1c016.
SHA256 binaire : 63c4e3070694a6ed6543c9d924e14b7cd7589df51195c775ef86ea857f71b02a.

## Limites
- PA5 (LD2) est aussi exposée au connecteur et affectée à S2 par la conception. L'image diagnostic doit être utilisée sur la HIL seule, sans fils ni shield. Le firmware n'active pas les voies de laboratoire ; CAPS physical_outputs=true pendant une impulsion sur PA5, qualified=false et lab_outputs_enabled=false.
- Pulse nominal 500 ms par logiciel ; pas de mesure physique de durée ni de watchdog indépendant matériel. Les tests C de temps sont à horloge injectée. L'émulation ARM ne modélise pas les caractéristiques électriques du silicium. Le retour à l'inactivité est vérifié par CAPS, non par voltmètre ; le contrôle visuel est indispensable.
- Le client n'effectue pas de retry. Il tente STOP en cas d'échec. Le firmware refuse un nouveau SET pendant une impulsion, mais ne mémorise pas les séquences après expiration ; un doublon retardé pourrait déclencher une nouvelle impulsion limitée. Ce protocole de diagnostic ne doit pas être utilisé comme contrôleur universel.
- Les tâches ADC, DAC, PWM, acquisition DMA, shield et recette V01–V05 restent à développer et à qualifier. Pas de code DUT fourni ni imposé.
- Contrôle de développement distinct, non certification par un organisme tiers.

## Complément — timeout de connexion initiale

L'opérateur a communiqué un résultat de test LED avec completed=0, hil=null, error="Aucune réponse à HELLO", stop_ack=false. Le port ST-LINK reste visible. Aucune commande SET n'a été envoyée : le test s'est arrêté avant l'identification. La version effectivement exécutée sur la carte n'est donc pas confirmée par ce résultat.

Le client PC attend désormais 200 ms après ouverture et effectue jusqu'à trois tentatives HELLO initiales en cas de timeout, avec la charge utile utilisée lors de la recette précédente. Les commandes actives SET ne sont jamais rejouées automatiquement ; STOP reste tenté après un échec d'une commande active. Trois tests ajoutés couvrent le premier HELLO perdu, trois HELLO sans réponse et un SET sans réponse. 27/27 tests ciblés protocole/diagnostic/série réussis ; la suite graphique complète n'a pas été réexécutée dans ce nouvel environnement. Firmware HEX inchangé. L'essai matériel LED reste à effectuer, et la cause du timeout n'est pas établie.

## Recette physique du 1 janvier 2027
Journal opérateur : firmware 0.5.0-led-pulse, hil_led_test_ok, 3/3 impulsions, led_raw=1 pour chacune, auto_released=true pour chacune, STOP ACK, hello_attempts=1, error=null. La lecture numérique de PA5 et le retour à l'état inactif déclaré sont confirmés. L'observation visuelle, la durée réelle et l'impédance de sortie restent à confirmer ; aucune qualification des voies HIL-DUT.
