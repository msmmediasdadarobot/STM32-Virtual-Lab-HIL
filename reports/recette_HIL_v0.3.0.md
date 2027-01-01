# Procès-verbal de recette intermédiaire — HIL diagnostic v0.3.0

Date : 1 janvier 2027. Banc : HIL NUCLEO-L476RG seule, poste opérateur macOS.

## Élément de preuve

Résultat communiqué par l'opérateur après téléversement et exécution de la commande de diagnostic. Les données non nécessaires relatives au poste sont omises.

```json
{
  "status": "hil_diagnostic_ok",
  "hil": {
    "device": "STM32-Virtual-Lab-HIL",
    "protocol": 1,
    "firmware": "0.3.0-diagnostic",
    "qualified": false,
    "channels": [],
    "physical_outputs": false
  },
  "selected_port": "/dev/cu.usbmodem1203"
}
```

Le périphérique détecté est STM32 STLink, VID 1155 (0x0483), PID 14155 (0x374B). La capture STM32CubeProgrammer communiquée par l'opérateur montre le fichier HEX v0.3.0 téléchargé, adresse 0x08000000, taille 2,97 Ko et progression à 100 %.

| Contrôle | Résultat |
|---|---|
| Téléversement HIL | PASS, preuve opérateur |
| Détection USB/VCP macOS | PASS, preuve opérateur |
| Dialogue HELLO/CAPS réel | PASS, preuve opérateur |
| Version et protocole attendus | PASS |
| Capacités actives physiques | Verrouillées (CAPS déclare false, aucune voie) |
| Stabilité sur 100 dialogues | À exécuter |
| Recette shield, OE et voies actives | Non exécutée |

## Extension de diagnostic PC
Le script de diagnostic accepte désormais `--repeat 100`, conserve une seule session série, envoie exclusivement HELLO, vérifie CRC/COBS via le décodeur, continuité des séquences CAPS, identité constante et verrouillage déclaré. Il s'arrête au premier échec ; il n'effectue ni retry ni programmation. Les durées sont mesurées côté hôte et ne constituent pas une mesure de gigue STM32.

Campagne logicielle de cette extension : 46/46 tests Python réussis sur hôte Linux (2,59 s) et trois campagnes C PASS. La campagne matérielle répétée n'a pas encore été exécutée.

## Conclusion
Le premier échange USB applicatif PC–HIL sur matériel est validé sur preuve fournie par l'opérateur. Ce constat ne qualifie pas la chaîne matérielle complète ; aucun test physique de génération, capture, protection électrique ou DUT n'est déclaré réussi. Le banc doit rester limité au diagnostic. Le code DUT reste à la charge de l'étudiant.
