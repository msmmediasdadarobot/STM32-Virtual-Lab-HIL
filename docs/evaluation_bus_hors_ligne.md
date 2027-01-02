# Évaluation des communications — TP10, TP11 et TP12

En mode Simulation, sélectionner **Démo évaluation**, puis le TP et le scénario nominal ou défaut. Le tableau compare chaque élément fourni à la référence. Le filtre des défauts conserve les éléments FAIL ou INCONCLUSIF. L'export JSON contient la comparaison complète et l'empreinte SHA-256 de la source. Il ne modifie pas la capture originale.

| TP | Référence pédagogique | Vérification |
|---|---|---|
| TP10 | UART 115200 8N1, 1000 octets | Bits START/STOP, données LSB d'abord, TX et RX égaux à la séquence de référence |
| TP11 | I²C, adresse 7 bits 0x48, registre 0x00 | START, écriture, ACK, registre, RESTART, lecture de deux octets signés MSB d'abord, NACK final, STOP |
| TP12 | SPI mémoire, protocole du modèle mode 0 | WRITE 02 + adresse + donnée ; READ 03 + même adresse + 00 ; donnée MISO du troisième octet de READ |

Les vitesses, modes électriques et alignements ne peuvent pas être validés par ces symboles seuls. Le décodeur traite des mots binaires déjà extraits, pas des niveaux échantillonnés ni des fronts horodatés. MISO est indifférent pendant WRITE et pour les deux premiers octets de READ. Le troisième octet MOSI de READ est fixé à 00 dans le scénario de référence.

## Format d'import JSON

Objet strict à sept champs :
- `format`: `stm32-hil-bus-assessment-v1`
- `profile`: TP10, TP11 ou TP12.
- `source`: SYNTHETIC pour une démonstration, EXTERNAL_UNVERIFIED pour une capture externe.
- `reference`: TP10 `{"seed":85}` ; TP11 `{"temperature_centi":-525}` ; TP12 `{"address":42,"data":165}`.
- `complete`: booléen attestant que tous les éléments sont fournis.
- `lost_records`: entier non négatif déclarant les pertes.
- `records`: liste chronologique, au maximum 2000 éléments.

TP10 : chaque élément contient deux chaînes `tx` et `rx` de 10 bits (START, 8 bits LSB d'abord, STOP). La séquence attendue est (seed + index) modulo 256, index de 0 à 999. L'alignement des deux directions est fourni, non vérifié.

TP11 : chaque élément contient `event` (START, RESTART, STOP ou BYTE). BYTE ajoute `bits`, chaîne de 9 bits (8 bits MSB d'abord, puis ACK=0 ou NACK=1). La température est un entier signé en centièmes de degré, entre −4000 et 12500.

TP12 : chaque élément représente une transaction CS déclarée, avec les chaînes `mosi` et `miso` de 24 bits, MSB d'abord. Adresse et donnée sont des octets.

## Verdicts

PASS : capture déclarée complète et sans perte, tous les éléments attendus conformes.
FAIL : écart, élément manquant ou supplémentaire dans une capture déclarée complète et sans perte.
INCONCLUSIF : capture déclarée incomplète ou perte déclarée ; les comparaisons positionnelles ne sont pas fiables.
Un fichier mal formé est refusé.

L'interface **Importer JSON** accepte ce format. Les résultats exportés ne sont pas des captures réimportables. Pour produire un fichier synthétique à partir du générateur intégré :

```bash
python -c 'import json; from stm32_hil.assessment_demo import make; print(json.dumps(make("TP11", True)))' > tp11_defaut.json
python -m stm32_hil.bus_assessment tp11_defaut.json --report evaluation_tp11.json
```

Le CLI retourne 0 pour PASS, 2 pour FAIL/INCONCLUSIF, 1 pour une erreur de fichier.

## Lecture des graphiques PWM et analogiques

Les points verts, rouges et orange représentent PASS, FAIL et INCONCLUSIF. Les bandes montrent la tolérance nominale (les verdicts prennent aussi en compte les incertitudes selon les évaluateurs). TP14 présente la durée haute en ms sur le graphique ; les tableaux conservent les µs. TP07/08 affichent aussi les échantillons individuels et l'erreur maximale absolue en mV, avec le seuil nominal de 60 mV.

Aucun port série n'est requis. Aucun rapport importé ne qualifie la liaison HIL–DUT ou n'autorise des sorties.
