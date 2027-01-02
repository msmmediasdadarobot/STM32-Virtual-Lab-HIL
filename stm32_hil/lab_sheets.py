"""Fiches pédagogiques pour le catalogue de référence, sans accès matériel."""
from .profiles import load_catalog
from .pedagogy import PROFILES

# Each tuple: preparation, experiment, analysis, deliverable.
TASKS={
"TP01":("Configurer une sortie GPIO et une temporisation de clignotement.","Observer le signal à 1 Hz, puis modifier la fréquence du modèle.","Mesurer période et durée haute ; calculer fréquence et rapport cyclique.","Chronogramme annoté et tableau de mesures."),
"TP02":("Distinguer entrée logique, sortie logique et état du bouton.","Actionner et relâcher le bouton virtuel plusieurs fois.","Comparer les deux états et mesurer le retard de réponse.","Chronogrammes bouton/LED et tableau des délais."),
"TP03":("Expliquer le front montant et le rôle d'une interruption EXTI.","Produire plusieurs fronts espacés et observer les impulsions.","Compter les impulsions et mesurer le délai front/réponse.","Chronogramme et relevé des délais."),
"TP04":("Relier horloge, préscaler et registre de période du timer.","Observer le signal périodique à 1 kHz.","Mesurer les périodes disponibles ; expliquer l'erreur relative.","Calcul de configuration et relevé de fréquence."),
"TP05":("Expliquer la capture du compteur sur deux fronts successifs.","Appliquer successivement 100, 500 et 1000 Hz.","Comparer les fréquences estimées à la consigne.","Tableau fréquence de référence, mesure, erreur relative."),
"TP06":("Relier la tension d'entrée au rapport cyclique PWM.","Essayer 0,5 ; 1,5 et 2,5 V ; observer le moteur virtuel.","Comparer le duty attendu et mesuré ; tester l'influence de la charge.","Courbe duty/tension et commentaire sur le modèle moteur."),
"TP07":("Expliquer la résolution 12 bits et la référence nominale.","Appliquer 0,3 ; 1,5 et 2,8 V.","Comparer les codes aux valeurs théoriques et calculer l'erreur de tension.","Tableau des codes, tensions reconstruites et erreurs."),
"TP08":("Expliquer la conversion numérique-analogique.","Appliquer des consignes 0,5 ; 1,5 et 2,5 V.","Comparer tension observée et consigne.","Courbe de transfert et erreurs maximales."),
"TP09":("Expliquer le transfert DMA, le tampon et les deux canaux ADC.","Exécuter le scénario des 100 blocs aux deux paliers.","Vérifier les moyennes par canal et les blocs manquants.","Tableau des erreurs et bilan de complétude."),
"TP10":("Décrire une trame UART 8N1 et le débit nominal.","Exécuter l'écho et observer les trames TX/RX.","Comparer les octets transmis et reçus, rechercher une divergence.","Trace annotée et bilan des octets."),
"TP11":("Décrire adresse, registre, ACK et ordre des octets I²C.","Essayer une température positive puis négative.","Décoder le mot signé, puis vérifier le comportement NACK simulé.","Trame annotée et valeurs décodées."),
"TP12":("Décrire CS, SCK, MOSI et MISO en mode SPI 0.","Écrire puis relire plusieurs octets dans la mémoire virtuelle.","Vérifier adresse, commande, donnée relue et défaut éventuel.","Table de transactions et bilan de l'intégrité."),
"TP13":("Relier le temps aller-retour de l'onde à la distance.","Exécuter les consignes 10, 50 et 100 cm ; tester l'absence d'écho.","Comparer les distances et analyser le timeout.","Tableau des distances et trace d'un écho absent."),
"TP14":("Distinguer période PWM et largeur d'impulsion du servo.","Tester les angles 0, 90 et 180°.","Mesurer période et durée haute ; comparer les trois consignes.","Tableau des impulsions et courbe angle/durée haute."),
"TP15":("Identifier consigne, mesure, erreur et commande du PID.","Exécuter une consigne de 50 °C, puis désactiver le chauffage virtuel.","Comparer erreur finale et dépassement après 60 s.","Courbes nominale/défaut et verdicts."),
"TP16":("Expliquer tâches périodiques et événement asynchrone.","Exécuter le scénario avec deux tâches de 10 et 100 ms.","Analyser les périodes, les réponses et les retards.","Chronogramme et bilan des 100 événements."),
}

def sheet(profile):
    if profile not in PROFILES:raise ValueError("TP inconnu")
    p=load_catalog()[profile]
    prep,experiment,analysis,deliverable=TASKS[profile]
    return dict(title=f"{profile} — {p.title}",objective=p.objective,prep=prep,
                experiment=experiment,analysis=analysis,expected=p.expected,
                deliverable=deliverable,channels=", ".join(p.channels))
