# Recette de non-régression locale du firmware universel 0.31.0

HIL seule, DUT déconnectée, aucune liaison entre les cartes. Aucun reflash requis.
Fermer l'application graphique et CubeProgrammer avant les commandes série.
Vérifier que la HIL est identifiée et que le port reste correct après chaque
reconnexion USB. Arrêter à la première erreur ; ne pas poursuivre une recette
active si SAFE_IDLE n'est pas confirmé. Couper l'USB avant tout changement de
montage ; vérifier le brochage et la résistance de 1 kΩ avant remise sous tension.

## 1 — Sans fil : état et première acquisition B1

```bash
python -m stm32_hil.diagnostics --auto --safety --report hil_safety_before.json
python -m stm32_hil.buffered_capture --port /dev/cu.usbmodem1303 --isolated --report hil_b1_before.json
```

Appuyer et relâcher B1 plusieurs fois pendant les 12 s.

## 2 — Boucle locale PWM

HIL seule et hors tension : PA5/D13 → 1 kΩ → PA8/D7. Aucun autre fil.
Après reconnexion, vérifier le port actuel et SAFE_IDLE.

```bash
python -m stm32_hil.diagnostics --auto --safety
python -m stm32_hil.pwm_capture --port /dev/cu.usbmodem1303 --isolated --report hil_pwm_031.json
```

## 3 — Boucle locale analogique

Hors tension : retirer la boucle PWM. HIL seule : PA4/A2 → 1 kΩ → PA0/A0.
Après reconnexion, vérifier le port actuel et SAFE_IDLE.

```bash
python -m stm32_hil.diagnostics --auto --safety
python -m stm32_hil.analog_scope --port /dev/cu.usbmodem1303 --isolated --report hil_analog_031.json
```

## 4 — Sans fil : seconde acquisition B1 et état final

Hors tension : retirer la liaison analogique. Après reconnexion, vérifier le port.

```bash
python -m stm32_hil.diagnostics --auto --safety
python -m stm32_hil.buffered_capture --port /dev/cu.usbmodem1303 --isolated --report hil_b1_after.json
python -m stm32_hil.diagnostics --auto --safety --report hil_safety_after.json
```

Appuyer et relâcher B1 pendant les 12 s, selon un rythme différent du premier essai.

## 5 — Contrôle hors ligne

```bash
python -m stm32_hil.universal_receipt \
  --safety-before hil_safety_before.json \
  --buffer-before hil_b1_before.json \
  --pwm hil_pwm_031.json \
  --analog hil_analog_031.json \
  --buffer-after hil_b1_after.json \
  --safety-after hil_safety_after.json \
  --report hil_receipt_031.json
```

Le verdict PASS_LOCAL_REPORTS atteste la cohérence des six rapports, dont les
mesures recalculées à partir des données brutes, les acquittements STOP des
recettes actives et les états SAFE_IDLE. Il ne prouve pas l'ordre des essais,
l'origine matérielle des fichiers, la calibration ni la protection électrique.
Les sorties générales restent verrouillées. Aucun programme DUT requis.
