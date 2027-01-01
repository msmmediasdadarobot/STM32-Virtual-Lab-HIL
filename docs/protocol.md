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
