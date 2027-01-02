# Recette locale — diagnostic universel 0.31.0

Matériel : NUCLEO-L476RG HIL seule ; DUT et tous câbles de signaux retirés hors tension.

1. Mettre à jour le dépôt et activer l'environnement Python.
2. Avec STM32CubeProgrammer, sélectionner uniquement la HIL, programmer et vérifier `firmware/HIL_L476RG/images/hil_universal_status_v0.31.0.hex`, réinitialiser la carte puis fermer le programmateur.
3. Identifier le port série actuel. Avec une seule carte STLink connectée :

```bash
python -m stm32_hil.diagnostics --auto --safety --report hil_safety_031.json
```

Avec plusieurs ports, sélectionner explicitement celui de la HIL, identifié préalablement.
Le rapport doit indiquer firmware 0.31.0-universal-status, status hil_safety_idle,
safety SAFE_IDLE, safe_state SAFE, buffer_busy false, physical_outputs false,
g1_idle true, lab_outputs_enabled false, qualified false et channels [].
Aucun signal n'est généré par ce diagnostic. Si BUSY, attendre la fin de la recette ;
si FAULT, arrêter, vérifier hors tension puis réinitialiser ; ne pas relancer
automatiquement ni connecter la DUT. UNKNOWN caractérise notamment l'ancienne image.
Le résultat SAFE_IDLE ne qualifie aucun chemin électrique.
