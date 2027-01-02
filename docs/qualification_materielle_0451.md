# Qualification matérielle ciblée — NucleoLab HIL 0.45.1

## Périmètre

Deux NUCLEO-L476RG (HIL instrumentale, DUT indépendante). Firmware HIL 0.31.0-universal-status maintenu. Les 16 TP sont déclarés réalisés et fonctionnels par le responsable scientifique ; la recette suivante vise exclusivement la configuration actuelle et sa traçabilité. Elle ne constitue pas une nouvelle campagne d'apprentissage.

## Phase H0 — HIL seule, lecture seule

Fermer STM32 Virtual Lab HIL et les outils série. HIL seule, sans DUT ni liaison externe : ouvrir le terminal dans le dépôt, activer l'environnement Python, puis :

```bash
python -m stm32_hil.diagnostics
python -m stm32_hil.hardware_qualification preflight --auto --report H0_initial.json
```

Avec plusieurs ports ST, ne pas utiliser --auto : identifier le port de la HIL et utiliser --port PORT_HIL. Le préflight envoie trois HELLO/CAPS uniquement. Critère logiciel : PASS_READ_ONLY, 3/3, SAFE_IDLE, firmware 0.31.0-universal-status, sorties générales verrouillées. Une absence de port ou un résultat INCONCLUSIF impose l'arrêt de la progression.

## Phase H1 — Référence électrique

Avant toute liaison, appliquer les exigences de [qualification HIL–DUT](qualification_hil_dut.md) et [interface numérique protégée TP02](interface_protegee_tp02.md) à l'interface effectivement utilisée. Le responsable vérifie et consigne les révisions, schémas, directions, alimentations, protections, états statiques, comportement à la perte d'alimentation, au reset et les transitoires. Le simple fait que les TP aient fonctionné ne remplace pas ce contrôle. Réutiliser le dossier existant s'il correspond exactement au matériel et câblage. Aucune activation si une preuve de protection manque ; aucune modification de câblage sous tension.

## Phase H2 — Recette TP02 documentée

Uniquement si H1 est effectivement validée, avec les deux cartes dans la configuration vérifiée, la DUT exécutant son propre firmware et la HIL identifiée :
1. Fermer l'application. Lancer (remplacer PORT_HIL par le port réel) :
```bash
python -m stm32_hil.hardware_qualification preflight --port PORT_HIL --stage before --report H2_before.json
```
2. Si PASS_READ_ONLY, ouvrir l'application, choisir mode RÉEL et Recette protégée TP02. Vérifier le même port ; confirmer les protections seulement si vérifiées. Utiliser une impulsion unique, exporter le rapport JSON H2_pulse.json.
3. Fermer l'application. Sans changement de configuration, lancer :
```bash
python -m stm32_hil.hardware_qualification preflight --port PORT_HIL --stage after --report H2_after.json
```
4. Consolider hors ligne :
```bash
python -m stm32_hil.hardware_qualification review --before H2_before.json --pulse H2_pulse.json --after H2_after.json --protection-evidence dossier_electrique.pdf --report H2_receipt.json
```

Critères : identité USB déclarée stable (empreinte du numéro de série ST-LINK), même version PC, chronologie cohérente, 0→1→0, une impulsion terminée, STOP acquitté, SAFE_IDLE final. Le fichier du dossier électrique reste local ; son empreinte n'en vérifie pas le contenu. Le verdict PASS_TP02_REPORTS signifie cohérence des rapports, non certification de la liaison. Aucun déverrouillage. Un résultat incomplet ou STOP incertain impose d'arrêter et de faire contrôler le montage.

## Phase H3 — Extension progressive

Qualifier ensuite les voies numériques, PWM, ADC/DAC et communications, en utilisant les mesures historiques documentées et en complétant uniquement les preuves manquantes de la configuration courante. Ne pas passer à une activation générale par simple changement de drapeau ; protocoles de sécurité et ressources matérielles doivent être qualifiés par profil. L'architecture Desktop + Web locale garde un seul propriétaire du port série.
