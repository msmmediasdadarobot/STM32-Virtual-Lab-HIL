# Architecture technique — STM32 Virtual Lab HIL

## Organisation

PC : application PySide6 / PyQtGraph → service de simulation ou diagnostic série → HIL NUCLEO-L476RG → interface protégée (à qualifier) → DUT NUCLEO-L476RG.

| Module | Responsabilité |
|---|---|
| profiles | Catalogue JSON des expériences TP01–TP08 |
| simulation | Temps virtuel, commandes, signaux et modèle de référence |
| measurement | Vmin/Vmax, moyenne, RMS, fréquence, rapport cyclique |
| validation | Contrôles reproductibles du modèle |
| storage | Session SQLite / export CSV |
| serial_link | Détection ports, HELLO et CAPS exclusivement |
| protocol | Sérialisation, CRC, COBS, décodeur borné |
| ui | Poste graphique et contrôle de session |
| firmware | Noyau portable de diagnostic et mise en sécurité |

Les mesures simulées et le diagnostic réel sont des modes séparés. Le cœur de simulation ne dépend ni du port série ni de l'interface graphique. Les profils sont des ressources embarquées dans le package Python.

## Sécurité électrique

Le fichier pinout.json décrit des affectations de conception, pas un plan de câblage prêt à connecter. Le shield doit garantir masse commune, signaux 3,3 V, protection, isolement des sorties au reset, et absence de contention. PA5 est partagé avec LD2 : S2/A2 restent optionnels désactivés jusqu'à qualification. Les broches SWD et le VCP sont réservées. Aucune alimentation entre cartes via les broches de signaux. Les sorties ne seront accessibles qu'après qualification électrique.

Références techniques à utiliser pour l'intégration : ST UM1724 (Nucleo-64), DS10198 (STM32L476xx), RM0351 (STM32L4x5/L4x6). Le cahier des charges fixe les affectations et les essais de recette.

## Modèles

GPIO et timer : signaux logiques 0/3,3 V ; EXTI : événement sur front montant ; PWM : consigne normalisée V/3,3 ; ADC/DAC : quantification idéale 12 bits avec référence 3,3 V. Pour le moteur, la commande relative correspond au rapport cyclique ; aucune dynamique mécanique n’est calculée. Les mesures numériques sont calculées à partir des traces temporelles synthétiques. La simulation ne reproduit pas la microarchitecture ni l'exécution d'instructions ARM.
