# NucleoLab HIL 0.46.0 — Double correction et portail hybride

## Mise en service

Conserver les deux bases existantes `~/.stm32_hil/sessions.sqlite3` et `~/.stm32_hil/sessions-pedagogy.sqlite3`. Avant mise à jour, fermer les processus du laboratoire et effectuer une sauvegarde institutionnelle des deux bases. Les nouveaux registres sont créés sans modifier les tables des notes officielles.

Dans Desktop, se connecter en enseignant, ouvrir Recherche scientifique puis Protocoles prospectifs. Enregistrer le protocole pédagogique et sa référence d'autorisation institutionnelle. Ouvrir ensuite Double correction :

1. Créer trois comptes correcteurs distincts ; communiquer chaque mot de passe temporaire individuellement. Changement obligatoire à la première connexion.
2. Préparer les productions anonymisées sélectionnées selon le protocole. Ne pas utiliser de nom, groupe, numéro d'étudiant ou information permettant d'inférer la modalité dans le code ou dans le fichier. Le responsable conserve la correspondance dans un espace institutionnel distinct.
3. Enregistrer un dossier avec un code anonyme, l'empreinte de la production et les trois correcteurs A/B/C. Distribuer la même production anonymisée hors plateforme aux évaluateurs concernés. Aucun fichier de production n'est copié par le module et aucun fichier individuel n'est publié.

## Portail Web local

Depuis le même dépôt et environnement Python, dans un deuxième terminal :

```bash
python -m stm32_hil.local_portal
```

Ouvrir http://127.0.0.1:8766. Utiliser le type de compte correspondant. Les comptes existants enseignant/étudiant restent valables ; les correcteurs ont leur propre domaine d'identité restreint.

- Étudiant : consulter ses séances et l'état de ses carnets ; édition et simulation via Desktop.
- Enseignant : consulter le registre scientifique et les agrégats ; créer comptes, attribuer dossiers et auditer depuis Desktop.
- Correcteur : consulter uniquement les codes et empreintes des dossiers attribués ; coter les 17 sous-critères /100. A/B ne voient pas la note de l'autre ni le groupe. C ne reçoit le dossier qu'en cas d'arbitrage. La production elle-même doit être anonymisée par le responsable.

La session Web expire après une heure et le compte peut être désactivé ou son mot de passe réinitialisé depuis Desktop. La révocation est contrôlée lors de chaque requête. Fermer le serveur par Ctrl+C.

## Règles scientifiques

Les 17 cotations entières sont contrôlées par leur barème ; total /100 et niveau diagnostic N0…N3 calculés. Chaque soumission est irréversible dans l'application. Sur les deux scores initiaux :
- Écart absolu ≤5 et écart de niveau diagnostic <2 : moyenne.
- Écart >5 et ≤10 et écart de niveau <2 : concertation puis deux confirmations de la même note entière de consensus.
- Écart >10 ou écart de niveau ≥2 : correction C indépendante, médiane des trois notes.
- Si les deux confirmations de consensus sont différentes, recours à C et médiane. Cette règle complémentaire doit être inscrite au protocole avant collecte.

Les cotations initiales et l'arbitrage restent séparés des notes pédagogiques officielles. L'enseignant peut consulter l'audit lorsque A et B ont tous deux verrouillé leur grille. Export agrégé : effectif des paires, états, ICC(A,1) et kappa linéaire descriptifs ; aucun intervalle de confiance automatique pour cette nouvelle collecte. L'ANCOVA historique reste dans le module existant et n'est pas recalculée sur les dossiers prospectifs.

## Réseau local HTTPS (phase pilote)

L'accès par défaut est limité à la boucle locale. Pour un pilote sur le réseau local, le responsable technique doit disposer d'un certificat serveur valide pour l'adresse IP privée de la machine, d'une clé privée protégée et d'une chaîne de confiance installée sur les postes clients. Ne pas ignorer les alertes de certificat. Restreindre le pare-feu au réseau d'enseignement autorisé. Exemple de commande (remplacer les valeurs par les références institutionnelles) :

```bash
python -m stm32_hil.local_portal --bind IP_PRIVEE_DU_SERVEUR --port 8766 --cert certificat.pem --key cle_privee.pem
```

Le portail refuse l'écoute sur toutes les interfaces et l'ouverture LAN sans TLS. Ses sessions, contrôles de rôle, limite de requêtes simultanées et protection CSRF font partie de la recette. Pour une exploitation institutionnelle à plusieurs postes, valider encore les certificats, le pare-feu, la charge, les sauvegardes et la confidentialité. Ce serveur pilote n'est pas destiné à Internet.

## Recette fonctionnelle

Créer uniquement des dossiers synthétiques pour la recette logicielle et des comptes de test séparés. Vérifier les cas de moyenne, consensus, troisième correction et désaccord de consensus ; refus de deuxième soumission, dossier non attribué, score hors barème et compte révoqué. Vérifier les notes officielles inchangées, les accès par rôle, la persistance et la simultanéité des connexions. Sur macOS/Windows, contrôler les deux interfaces en parallèle. Aucun branchement ni reflashage n'est nécessaire pour ces fonctionnalités.
