# Analyseur logique tamponné B1

## Configuration
- Application PC 0.17.0 et firmware HIL 0.16.0-buffered.
- HIL seule, DUT débranchée, retirer toutes les liaisons de signal ; aucune résistance nécessaire.
- Base de temps interne nominale, pas de mesure de fronts par capture matérielle.

## Démarrage
Depuis le dépôt, environnement virtuel actif :

```bash
git pull
python -m stm32_hil.ui
```

Dans le mode **RÉEL — diagnostic**, sélectionner le port de la HIL puis **Analyseur tamponné B1 — 1 kHz**. Confirmer le montage isolé. Cliquer **Capturer 12 s** et appuyer/relâcher B1 plusieurs fois pendant la phase Acquisition HIL, avant le transfert.

Le chronogramme de PC13 est affiché après transfert des 12 000 échantillons. Zoom horizontal à la souris ; Vue complète pour revenir aux 12 secondes. Les exports JSON et CSV conservent les mesures brutes, dont PC7 non connecté (à ne pas interpréter). Le verdict porte sur B1 et la cadence interne, pas sur un programme étudiant.

Annuler côté PC interrompt le transfert/attente ; si une capture HIL a démarré, celle-ci se termine automatiquement à sa limite de 12 secondes. Attendre avant de relancer. Fermer les autres clients série.

Lancement direct possible :

```bash
python -m stm32_hil.buffered_monitor --port /dev/cu.usbmodem1203
```

## Critères de recette
- 12 000/12 000, aucune erreur, chronogramme présentant les niveaux 0/1 de B1.
- Cadence interne conforme aux seuils du diagnostic, au moins deux transitions stables.
- Export CSV de 12 000 lignes de données et rapport JSON complet.
- Sorties générales désactivées ; aucune liaison DUT.
