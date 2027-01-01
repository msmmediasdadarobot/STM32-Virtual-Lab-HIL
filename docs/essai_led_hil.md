# Essai de sortie GPIO LD2 — HIL v0.5.0

## Conditions
HIL NUCLEO-L476RG exclusivement, reliée au PC par USB. **Débrancher tout fil externe, shield, DUT et autre équipement avant de programmer ou d'exécuter cette image.** LD2 est reliée à PA5/D13, également présent sur CN10-11 et affecté à S2 dans la conception future. L'essai ne vaut pas qualification de S2. Aucune autre sortie de laboratoire n'est activée.

## Procédure
1. Programmer `firmware/HIL_L476RG/images/hil_led_pulse_v0.5.0.hex` via STM32CubeProgrammer, avec vérification. L'image remplace v0.4.0 ; l'ancienne image reste disponible dans le dépôt.
2. Fermer/déconnecter CubeProgrammer, réinitialiser la HIL.
3. Depuis la racine du dépôt avec l'environnement Python activé :
```bash
git pull
python -m stm32_hil.diagnostics --port /dev/cu.usbmodem1203 --led-test --isolated
```
4. Observer LD2, LED utilisateur verte (à distinguer de la LED ST-LINK). Trois impulsions de 500 ms nominales sont demandées. Vérifier qu'elle s'éteint entre les impulsions et reste éteinte après le test.

Le logiciel PC vérifie CAPS initiale inactive, ACK corrélé avec IDR PA5 lu à 1, CAPS inactive après chaque attente, puis STOP confirmé. Le timeout firmware est appliqué en logiciel, sur la boucle principale. Il ne constitue pas un interverrouillage matériel ou un watchdog physique. Une perte de connexion ne doit pas être interprétée comme preuve d'isolement. En cas de LED restant allumée, débrancher USB puis revenir au firmware v0.4.0.

## Protocole
SET JSON canonique `{"diagnostic":"led_pulse","isolated":true}` ; durée non modifiable, 500 ms. Toute autre commande active ou ARM est refusée. Une nouvelle impulsion pendant l'impulsion en cours est refusée. STOP, FAULT et expiration appellent l'isolation PA5 (mode analog sans pull). CAPS expose diagnostic_led=PA5 et physical_outputs=true pendant la seule impulsion ; lab_outputs_enabled=false et qualified=false restent invariants. L'état inactive déclaré après attente vérifie le comportement logiciel, pas une mesure électrique de haute impédance. La LED visuelle confirme l'observation utilisateur.

## Références
ST UM1724, §7.6 et tableau 23, NUCLEO-L476RG : LD2 sur D13/PA5, niveau haut actif. RM0351, GPIO MODER, BSRR, IDR.
