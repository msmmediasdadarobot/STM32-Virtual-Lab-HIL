# Gestion pédagogique locale — STM32 Virtual Lab HIL

Dans l'en-tête de l'application, ouvrir **Évaluations**. Le registre utilise une base SQLite indépendante des sessions de simulation. Aucun serveur, port série, compte distant ni bibliothèque supplémentaire n'est requis pour le CSV. La lecture XLSX utilise openpyxl en option.

## Procédure

1. Onglet **Étudiants** : cliquer sur **Ajouter étudiant**, renseigner l'identifiant unique, le nom, le groupe et la promotion puis cliquer sur **Enregistrer**. La ligne apparaît et est sélectionnée automatiquement. En cas d'erreur, le formulaire conserve les valeurs et affiche le motif. Sélectionner une ligne pour modifier le nom ou l'affectation.
2. Onglet **Sessions** : créer une séance avec son intitulé, TP01–TP16, groupe et barème numérique. Par défaut PASS = 20, FAIL = 0 ; les deux valeurs sont configurables de 0 à 20, FAIL ≤ PASS. Une nouvelle session porte un nouveau barème.
3. Onglet **Évaluations HIL** : sélectionner un étudiant et une session du même groupe, puis **Importer JSON**. Sélectionner une capture compatible ou un résultat JSON exporté par le laboratoire.
4. Consulter la tentative, le rapport et les revues. Le bouton **Exporter original** conserve à l'identique le fichier importé.
5. Pour un rapport externe avec verdict PASS ou FAIL, sélectionner la tentative, choisir **Revoir / noter**, renseigner l'enseignant et la justification, contrôler le travail et confirmer. Une proposition basée sur le barème peut être ajustée. Une note enregistrée peut être retirée par une revue justifiée. Les décisions antérieures restent dans l'historique.
6. Sélectionner les filtres souhaités : **CSV des résultats** exporte les lignes visibles ; **PDF individuel** exige un étudiant sélectionné et inclut ses tentatives selon les filtres.

Le fichier importé n'est jamais modifié. Le registre conserve ses octets, son empreinte SHA-256, l'empreinte de la source déclarée, la date UTC, l'étudiant, la séance et le résultat. Une même empreinte de source ne peut être archivée deux fois pour le même étudiant et la même séance.

## Provenance et verdict

| Source / traitement | Signification |
|---|---|
| SYNTHETIC | Démonstration ; aucune note attribuable |
| EXTERNAL_UNVERIFIED | Origine externe déclarée et non authentifiée |
| RECALCULATED | Capture importée et évaluée à l'aide des règles locales |
| IMPORTED_REPORT | Rapport importé tel que déclaré ; verdict non recalculé |

Un rapport importé est contrôlé pour son format, profil, métadonnées et empreinte déclarée ; l'intégrité de son verdict ou sa provenance ne sont pas certifiées. Les champs synthétiques ou externes sont des déclarations du fichier, et non une preuve d'identité du DUT. Le calcul du hash local ne constitue pas une signature indépendante. Aucun import ne qualifie le matériel. La revue doit vérifier le travail réel, l'identité et les documents de mesure avant attribution.

PASS et FAIL externes ont une proposition de note, jamais une note automatique enregistrée. INCONCLUSIF et SYNTHETIC ne sont pas notables. Le tableau de bord compte toutes les tentatives et indique séparément la moyenne descriptive des dernières tentatives externes notées par étudiant et session, sans retenir le meilleur essai ni compter les démonstrations. Une nouvelle tentative externe non revue peut donc laisser la session sans note courante. Cette moyenne n'est pas une note de module officielle.

## Conservation des données

La base par défaut est `~/.stm32_hil/sessions-pedagogy.sqlite3`. Elle reste locale ; le registre n'est pas un système multi-utilisateur authentifié. Utiliser un compte système protégé, limiter l'accès aux fichiers et conserver les sauvegardes de la base hors de l'application fermée. Les PDF et CSV contiennent des données nominatives : les partager uniquement avec les personnes autorisées. La gestion des notes est déclarative ; aucun compte ni signature d'enseignant n'est authentifié.

## Gestion collective des étudiants

Exporter **Modèle CSV** dans l’onglet Étudiants et remplir les quatre colonnes `code;nom;groupe;promotion`. Le code est unique dans tout le registre, même pour un étudiant archivé ; conserver les codes et promotions en texte (zéros initiaux). Les formats CSV UTF-8 avec séparateur point-virgule, virgule ou tabulation sont acceptés. Pour importer directement un XLSX (première feuille, quatre colonnes en texte, sans formule), installer au besoin `python -m pip install openpyxl`. Le CSV exporté par Excel reste utilisable sans cette dépendance.

**Importer CSV / Excel** affiche un aperçu puis demande confirmation. Tout doublon ou ligne invalide annule le lot entier, sans écrasement. Limite : 10 000 lignes et 8 Mo. Les filtres code/nom, groupe, promotion et état actif/archivé s'appliquent au registre et au suivi.

**Archiver / réactiver** conserve le dossier, les tentatives et les notes. Un étudiant archivé ne peut pas recevoir de nouvelles tentatives ; son historique reste consultable. **Supprimer (sans historique)** retire uniquement un étudiant dépourvu de tentatives après confirmation. Les étudiants ayant un historique doivent être archivés.

## Suivi des TP et fiches

L'onglet **Suivi des TP → Résultats HIL** présente les 16 TP par étudiant selon les filtres Étudiants. La cellule représente la dernière tentative externe importée pour ce TP, toutes sessions confondues. Le verdict externe demeure non authentifié ; une note n'apparaît que si elle a été explicitement revue. Une tentative externe plus récente non notée remplace l'ancienne dans ce relevé, sans effacer l'historique. Les démonstrations ne comptent ni dans les TP observés ni dans les notes. La moyenne descriptive porte uniquement sur les cellules notées (une par TP) ; les absences ne sont pas assimilées à zéro. Le tableau de bord historique reste calculé par session. Le relevé CSV reprend les filtres et distingue verdicts, notes, couverture et moyenne descriptive.

**Fiches TP** présente les objectifs, préparation, manipulations simulées, critères de référence, analyse et travail à rendre pour chaque TP01–TP16. Les essais matériels ne sont pas activés par cette page.

Les groupes des sessions sont identifiés par leur libellé, indépendamment de la promotion : utiliser des libellés uniques par cohorte lorsqu'elles coexistent (ex. M1-2026-G1).

## Carnets de TP

Voir [Carnet de TP local](carnet_tp.md). L'onglet **Rapports remis** permet de consulter, noter manuellement et exporter les comptes rendus sans import JSON. Le tableau de bord affiche séparément les compteurs des rapports et des tentatives HIL. **Suivi des TP → Comptes rendus** affiche la dernière remise par TP avec sa note manuelle éventuelle et un export CSV indépendant. Un brouillon ne remplace pas une remise. Les carnets sont indépendants des tentatives d'évaluation ; aucune note n'en résulte automatiquement. Les notes de rapports et HIL ne sont jamais fusionnées dans une moyenne. La suppression d'un étudiant est également interdite si un carnet existe.
