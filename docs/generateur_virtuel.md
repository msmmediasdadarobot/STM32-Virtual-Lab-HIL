# Générateur de signaux — application PC 0.25.0

Le générateur analogique est disponible en SIMULATION, TP06 (PWM) et TP07 (ADC).

## Paramètres
- Formes : DC, sinus, triangle, carré et rampe en dent de scie.
- Décalage (consigne DC) : 0,2 à 3,0 V.
- Amplitude crête autour du décalage : 0 à 1,4 V ; crête à crête théorique 2 A.
- Fréquence : 0,1 à 20 Hz.
- Rapport cyclique du carré : 5 à 95 % (fraction au niveau haut).

La sortie simulée S1 est bornée à 0,2–3,0 V. L'indication d'écrêtage s'affiche si l'amplitude et le décalage demandent des tensions hors de cette plage. Le mode DC ignore les paramètres alternatifs.

## Expérience de référence
1. Choisir SIMULATION, TP07.
2. Régler le décalage à 1,5 V, le sinus à 1 Hz et l'amplitude à 0,5 V.
3. Armer puis démarrer. Afficher une fenêtre de 3 s.
4. Vérifier les valeurs extrêmes du sinus (min 1,0 V, max 2,0 V) et le code ADC 12 bits affiché.
5. Sélectionner Carré, puis rapport 30 %. Observer l'alternance entre 1,0 V et 2,0 V.
6. Exporter le CSV pendant que la simulation est en cours, puis arrêter.

Chaque changement de forme, amplitude, fréquence ou rapport cyclique redémarre la phase à l'instant simulé du changement ; les segments précédents sont conservés dans l'historique borné. Le potentiomètre ajuste le décalage indépendamment. La sortie de référence est une simulation, aucun signal n'est émis sur la HIL.
