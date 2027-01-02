# Feuille de route — Desktop + Web locale

La base 0.42, le firmware 0.31 et les 16 TP sont conservés. Le développement progresse par ajouts vérifiés.

1. **0.43 — Recherche locale.** Import explicite des deux formats documentés, calculs métrologiques et statistiques indépendants, registre agrégé, export JSON/CSV/HTML, accès enseignant Desktop et consultation Web loopback. Pas de modification firmware.
2. **0.44 — Recette.** Qualification logicielle Linux automatisée (Qt, import/export, droits enseignant/étudiant, accès Web), recette native macOS et Windows à effectuer. Le module reste limité aux formats historiques et aux agrégats. Tracer les versions historiques et la provenance de l'étude ; ne pas refaire les mesures historiques correctement documentées.
3. **0.45.0 — Études futures, lot A disponible.** Registre local versionné, empreinte immuable du protocole, référence d’autorisation, provenance rapprochée des deux documents et figures agrégées. **Lot B (0.46.0) :** correcteurs A/B indépendants et verrouillés, troisième correcteur, arbitrage audité ; import générique avec données manquantes explicites restant. Conserver données brutes sous contrôle local institutionnel séparées des notes officielles ; exports agrégés par défaut.
**Priorité immédiate 0.45.1 — Qualification matérielle ciblée :** H0 lecture seule, H1 protections documentées, H2 TP02, H3 extension par profil ; réutiliser les preuves historiques. Les acquis historiques sont conservés ; essais complémentaires uniquement lorsque nécessaires aux fonctionnalités nouvelles.

4. **0.46.0 — Services de données partagés.** Portail local à trois types de comptes et registre scientifique commun Desktop/Web ; le port série reste exclusivement Desktop. API instrumentale et propriétaire du port à consolider dans un lot ultérieur.
5. **0.47 — Extension multi-utilisateur.** Les sessions enseignant/étudiant/correcteur et le mode LAN TLS explicite sont disponibles en pilote 0.46.0. Ajouter rôles chercheur/admin distincts, fonctions pédagogiques Web complètes, qualification LAN et charge ; aucun contrôle matériel depuis navigateur avant qualification.
6. **Qualification physique ciblée.** Identifier versions, numéros de série, certificats, répétitions et plages ; réutiliser les preuves existantes exploitables. Tester uniquement les lacunes : protections, paires indépendantes, incertitude, STOP/bail, injection défauts et profils DUT non qualifiés.
7. **Distribution et publications.** Installateurs Windows/macOS, recette de chaque TP, packs indépendants Article 1 et Article 2, provenance et confidentialité contrôlées.

Critères de passage : résultats reproductibles, tests de non-régression, sécurité physique inchangée, versions et preuves traçables, pas d'attribution d'une étude antérieure au logiciel courant.
