# Recette fonctionnelle — Recherche 0.45.0

## Préenregistrement local
1. Ouvrir l’espace enseignant, puis Recherche scientifique et Protocoles prospectifs.
2. Créer une étude avec un code anonyme, le domaine et le fichier du protocole.
3. Vérifier la présence du code, de l’heure UTC et de l’empreinte SHA-256 ; tenter de réutiliser le code : refus.
4. Référencer le document d’autorisation institutionnelle et contrôler son empreinte. Une seconde référence est refusée. Cette opération ne constitue ni une vérification de consentement ni une certification de conformité.
5. Fermer puis rouvrir : les métadonnées persistent ; aucun contenu source ni nom de fichier n’est exporté.
6. En compte étudiant, vérifier que l’espace Recherche est inaccessible.

## Sources pédagogiques
Importer le DOCX actuel, la matrice kappa agrégée et la version antérieure explicitement synthétique. Les deux sources restent locales. En cas de discordance des annexes, doubles corrections ou scores du pilote, l’import est refusé. Confirmer que l’export contient les deux empreintes et que la provenance synthétique est visible.

## Export
Dans un dossier vide, exporter chaque étude séparément. Vérifier JSON, CSV, HTML et SVG. Le SVG est autonome et éditable dans un logiciel vectoriel. Un second export au même emplacement est refusé.

## Architecture
Le module ne sollicite aucun périphérique physique. Le Web local reste en lecture seule sur les agrégats historiques ; il ne rend pas publics les protocoles prospectifs. Les étapes physiques et multi-utilisateurs restent soumises aux recettes correspondantes.
