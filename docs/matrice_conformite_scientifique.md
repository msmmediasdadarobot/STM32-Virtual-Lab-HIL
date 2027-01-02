# Matrice de conformité scientifique — NucleoLab HIL

| Exigence | Situation / preuve | Priorité |
|---|---|---|
| DUT indépendant, HIL NUCLEO-L476RG | Diagnostic physique local disponible (firmware 0.31.0) ; interface protégée DUT non qualifiée dans son ensemble | P1 : essais ciblés HIL–DUT |
| 16 TP | Catalogue, simulations et évaluations hors ligne existants 0.42 ; maintien intégral ; réalisés en Master et fonctionnels à 100 % selon l’attestation du responsable du 02/01/2027 | P1 : qualification physique par profil |
| Metrologie | 34 couples référence/HIL historiques déclarés ; recalcul indépendant max 0,48 % ; aucune revendication d'étalonnage ou d'incertitude combinée | P1 : relier preuves, instruments, versions et conditions |
| Qualification actuelle | 0.45.1 : préflight lecture seule et revue TP02 protégée ; résultats réels de la nouvelle configuration non encore reçus | P1 immédiate |
| Transport PRO / commandes | Articles définissent COBS/CRC, bail et STOP ; diagnostic actuel ne prouve pas la conformité PRO entière | P1 : tests de contrat et sûreté |
| Grille /100 | 5 dimensions, 17 sous-critères intégrés au noyau ; règles d'arbitrage disponibles | P2 : workflow de notation verrouillé avec correcteurs distincts |
| Étude comparative | 60 dossiers déclarés réels et vérifiés par l’auteur le 02/01/2027 ; mention contradictoire générés/fictifs dans une version antérieure ; calculs reproductibles, piste de provenance conservée | P0 : documenter l’attestation, résoudre la contradiction et vérifier les autorisations avant publication |
| Recherche Desktop | Import des formats historiques, registre SQLite agrégé, exports locaux et grille ; recette Qt Linux automatisée réussie ; recette native macOS/Windows à effectuer | P1 |
| Protocoles prospectifs | 0.45.0 : registre local enseignant, protocole figé, référence d’autorisation, horodatage et acteur ; aucune donnée individuelle | P2 : comptes évaluateurs distincts, import générique, journal d’arbitrage |
| Web local | Consultation agrégée loopback en lecture seule, identifiants stables, session locale et refus des agrégats non conformes, sans accès matériel ; pas encore de réseau multi-utilisateur | P2 : API partagée, comptes et audit |
| Reproductibilité | Deux répertoires distincts, procédures, tableaux et figure SVG agrégée reproductibles à partir de sources locales | P1 : artefact PRO d'origine, données autorisées et limites |
| Publication | Aucune donnée individuelle dans Git ; versions historiques inconnues, aucune attribution rétroactive | P0 permanent |

Taxonomie obligatoire : **historical_reported_measurements** (mesures historiques déclarées), **reproduced_calculation** (calcul dérivé, hérite du statut de la source), **synthetic_test** (données fictives/démonstrations), **new_measurements** (nouvelle campagne, versions et preuves requises). Le statut source et la nature du résultat sont distincts.

Déclaration du responsable : [registre du 2 janvier 2027](../reports/attestation_responsable_2027-01-02.md). Qualification actuelle : [procédure 0.45.1](qualification_materielle_0451.md).
