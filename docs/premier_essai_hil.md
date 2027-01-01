# Premier essai de la HIL — diagnostic USB v0.3.0

## Préparation

Matériel : une NUCLEO-L476RG (HIL) connectée par le port USB ST-LINK. Ne connecter ni DUT, ni shield, ni fil sur les sorties de laboratoire pendant l'essai. Ne pas programmer une carte destinée à la DUT. Le firmware de diagnostic remplace l'application présente dans la flash de la HIL ; sauvegarder le firmware précédent s'il doit être conservé. Ne modifier aucun option byte et ne pas lancer d'effacement intégral.

## Téléversement

1. Ouvrir STM32CubeProgrammer sur le poste local.
2. Sélectionner ST-LINK/SWD, connecter et vérifier que la carte est bien la HIL NUCLEO-L476RG.
3. Ouvrir **Erasing & Programming** et sélectionner `firmware/HIL_L476RG/images/hil_diagnostic_v0.3.0.hex`.
4. Cocher la vérification après programmation et l'exécution après programmation. Démarrer la programmation ; vérifier que le logiciel annonce la réussite. Déconnecter la session de programmation.
5. Si nécessaire, appuyer sur RESET de la HIL.

Le fichier HEX contient les adresses de destination. L'image de diagnostic ne configure que USART2 sur PA2/PA3 (VCP ST-LINK) et l'horloge interne. Aucun canal de laboratoire n'est activé. Le prototype ne fournit pas l'isolation électrique du shield.

## Diagnostic sur ordinateur

Depuis la racine du dépôt, avec Python 3.11–3.14 :

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install pyserial
python -m stm32_hil.diagnostics
python -m stm32_hil.diagnostics --auto --report hil_diagnostic.json
```

Sous Windows : remplacer l'activation par `.\.venv\Scripts\Activate.ps1` (PowerShell) ou utiliser directement `.\.venv\Scripts\python.exe`. Si plusieurs ports ST sont détectés, identifier le port appartenant à la HIL et utiliser `--port <port>` au lieu de `--auto`. L'inventaire n'ouvre aucun port ; le diagnostic envoie uniquement HELLO au port choisi. Fermer tout moniteur série avant le test.

Le résultat attendu après flash est `status: hil_diagnostic_ok` et `firmware: 0.3.0-diagnostic`, avec `qualified: false` et `physical_outputs: false`. Une absence de port signifie que le VCP n'est pas détecté ; un timeout après détection signifie que la communication firmware n'a pas encore été établie. Ne pas câbler la DUT sur la seule base de ce résultat.

Pour tester 100 dialogues successifs sur une seule connexion, lancer :

```bash
python -m stm32_hil.diagnostics --auto --repeat 100 --report hil_stabilite.json
```

La campagne s’arrête au premier échec, sans retry, et affiche completed, requested et roundtrip_ms (durées côté PC). Seul HELLO est envoyé. Aucune mise à jour de firmware n’est nécessaire pour cette extension PC.

Le logiciel graphique permet aussi le diagnostic en sélectionnant RÉEL — diagnostic, le port de la HIL puis Identifier HIL (HELLO).

## Reproduire l'image

Installer Zig 0.15.2, Python 3 et lancer `sh scripts/build_hil_diagnostic.sh`. Pour un Zig non présent dans PATH, définir ZIG sur le chemin de l'exécutable. Le répertoire de sortie par défaut est firmware/HIL_L476RG/build/diagnostic. Les trois fichiers ELF, BIN et HEX sont produits. Pour un contrôle statique, lancer `python scripts/verify_hil_hex.py firmware/HIL_L476RG/images/hil_diagnostic_v0.3.0.hex`.

## Références techniques

- STMicroelectronics, [UM1724 — STM32 Nucleo-64 boards](https://www.st.com/resource/en/user_manual/um1724-.pdf), section USART communication.
- STMicroelectronics, [RM0351 — STM32L4x5/L4x6 reference manual](https://www.st.com/resource/en/reference_manual/dm00083560.pdf), RCC, GPIO et USART.
- STMicroelectronics, [DS10198 — STM32L476xx](https://www.st.com/resource/en/datasheet/stm32l476rc.pdf).
- STMicroelectronics, [UM2237 — STM32CubeProgrammer](https://www.st.com/resource/en/user_manual/dm00403500.pdf), programmation mémoire.
