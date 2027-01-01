# Acquisition tamponnée B1 — HIL seule

La version 0.16.0-buffered enregistre 12 000 états PC13 et PC7 simultanés dans la RAM. SysTick déclenche l'acquisition à 1 kHz nominal ; TIM2 libre à 1 MHz nominal (HSI16 / 16) horodate chaque lecture. Les 100 pages sont transférées après acquisition. Ce n'est ni un input capture de fronts ni un DMA. La base de temps n'est pas étalonnée. Le firmware ne pilote aucune sortie de laboratoire.

## Essai
Débrancher les deux cartes et retirer toutes les liaisons. DUT déconnectée. HIL seule, sans résistance ni câble de signal. Programmer avec vérification l'image firmware/HIL_L476RG/images/hil_buffered_v0.16.0.hex puis réinitialiser la HIL et fermer STM32CubeProgrammer.

Depuis le dépôt, git pull, environnement virtuel actif. Vérifier le firmware :
```bash
python -m stm32_hil.diagnostics --port /dev/cu.usbmodem1203
```
Puis :
```bash
python -m stm32_hil.buffered_capture --port /dev/cu.usbmodem1203 --isolated --report hil_buffered_b1.json --csv hil_buffered_b1.csv
```
Lorsque le terminal indique « Capture démarrée », appuyer et relâcher B1 plusieurs fois, environ une seconde par état, sur 12 secondes. Attendre ensuite le transfert. Ne pas modifier le montage pendant la capture. PC7 non connecté est flottant ; ses valeurs ne servent pas à la recette.

## Critères
12 000/12 000, pages consécutives sans erreur CRC, timestamps strictement croissants, intervalle moyen 990–1010 µs et chaque écart 500–1500 µs (seuils de recette logicielle, base nominale), au moins deux changements B1 entre plages stables de 20 échantillons. PASS signifie que cette recette B1 a réussi, pas qualification métrologique ni intercartes. Une acquisition nominale complète dure environ 11,999 s entre premier et dernier échantillon. Aucun verdict sur la tension ou les fronts exacts.

Si communication échoue, fermer les clients USB, attendre la fin de toute capture éventuellement en cours puis réessayer une fois ; aucun signal n'est généré. Le mode graphique D1 historique utilise toujours l'image 0.9.0 ; TP02 utilise 0.14.0 après protection vérifiée.
