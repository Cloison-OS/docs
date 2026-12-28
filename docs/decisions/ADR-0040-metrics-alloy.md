# ADR-0040 — Métriques de l'appliance par l'agent Alloy

- **Statut** : principe et raisons **DÉCIDÉ** (2026-12-27, porteur) ; mise en œuvre **PROPOSÉ** (A35) ; **révisé le 2026-12-28** : collecteur propre dans le socle, Alloy réduit en module optionnel
- **Liens** : [ADR-0038](ADR-0038-api-reference-contract-first.md) (l'API, référentiel parent), [ADR-0039](ADR-0039-web-interface.md) (interface web), [ADR-0032](ADR-0032-admin-interface-services.md) (services de l'interface d'administration), [ADR-0013](ADR-0013-api-language.md) (dépendances validées au cas par cas), [référentiel des routes](../architecture/api-routes.md)

## Contexte
L'interface web a besoin de métriques (débit des tunnels, état des services), que l'API n'expose pas. Le porteur avait retenu l'agent **Grafana Alloy** dans l'appliance, à l'écoute en local (`127.0.0.1:12345`), pour l'export vers Prometheus et vers S3. Exposer en plus des métriques propres à l'API ferait le travail deux fois.

## Décision (DÉCIDÉ 2026-12-27, porteur)
1. **Une seule chaîne de métriques** : celle de l'agent Alloy de l'appliance. Les métriques montrées par l'interface web viennent d'Alloy ; l'API ne calcule pas de seconde série.
2. **Raisons** :
   1. ne pas faire deux fois le travail ;
   2. rester compatible avec le plus grand nombre de solutions du marché (Prometheus, Grafana, stockage S3, OpenTelemetry) ;
   3. garder la main sur les méthodes d'authentification : Alloy n'est jamais joint directement depuis l'extérieur.
3. **L'API sert de mandataire vers Alloy** pour ses clients (interface web, CLI) : même authentification, mêmes politiques d'accès et même audit que le reste de l'API. Alloy reste à l'écoute sur la seule boucle locale.

## Mise en œuvre (PROPOSÉ, A35)
1. Route en lecture seule sous `/api/v0/metrics/`, qui relaie à Alloy un ensemble **fermé** de requêtes (liste blanche de chemins et de paramètres) ; ni l'interface d'administration d'Alloy ni son point de configuration ne sont relayés.
2. Export sortant (Prometheus `remote_write`, S3) configuré par l'API, avec des secrets en écriture seule (ADR-0026) ; flux sortant par le lien inter-Enclave filtré vers `edge`, comme NTP et DNS.
3. Placement d'Alloy dans une Enclave (`mgmt` ou `system`), utilisateur dédié sans shell, sandbox à définir.
4. **Dépendance** : Alloy est un binaire Go tiers, à valider au cas par cas (ADR-0013) : version, construction depuis les sources, composants compilés réduits au besoin, et contrôle « aucun interpréteur ».
5. Périmètre des premières métriques : tunnels (octets, paquets, IKE_SA, CHILD_SA, renouvellements), interfaces, services de l'appliance ; historique gardé par Alloy ou par la cible d'export, l'appliance ne devenant pas une base de séries temporelles.

## Révision du 2026-12-28 : collecteur dans le socle, Alloy en module optionnel (porteur)
**Constats** (Alloy 1.23.0) : Alloy **transporte** les métriques et ne les stocke pas ; il ne peut donc donner à l'interface que des valeurs instantanées. Il ne mesure ni les tunnels ni pf, que CloisonOS doit produire dans tous les cas. Le paquet FreeBSD pèse 354 Mio installés, plus que le système de base, pour plus de 1 100 modules Go déclarés.

**DÉCIDÉ** (2026-12-28, porteur) ; remplace les points 1 et 3 de la décision du 2026-12-27 :
1. **Socle** : un collecteur écrit pour le projet produit toutes les métriques, une seule fois, au format d'exposition Prometheus ; l'API le sert avec son authentification (Cloison-OS/cloisonos#76).
2. **Module optionnel** : un Alloy réduit et durci, sous un nom propre au projet, distribué par notre dépôt (ADR-0036), lit ce collecteur et exporte (Cloison-OS/build#41). Il n'est jamais joint de l'extérieur.
3. **Envois exigés du module** : **métriques** (Prometheus `remote_write`), **journaux** (destination compatible Loki) et **traces** (OTLP), plus l'**archivage vers S3**. Ce sont des envois sortants : ni Loki, ni Prometheus, ni stockage de traces ne sont intégrés à l'appliance. **Pull**, à l'image de `node_exporter`, par le socle seul.
4. **`GET /api/v0/metrics` toujours authentifiée** : elle révèle des noms de tunnels et des adresses. Un collecteur externe (Prometheus, Alloy) utilise un **compte de service dédié**, par **certificat mTLS de 24 h au plus, renouvelé automatiquement** (ADR-0026) ; pas de certificat long. Vérifié dans les sources : Prometheus et Alloy présentent un certificat client (`tls_config`) et le relisent sur disque, sans redémarrage.
5. Les raisons du 2026-12-27 restent valables : un seul travail, compatibilité avec le marché, authentification gardée.
6. Après le MVP.

**PROPOSÉ** :
1. `GET /api/v0/metrics` : formats texte Prometheus 0.0.4 et OpenMetrics 1.0.0, toujours authentifié. Pas de `/metrics` à la racine : le chemin se règle côté Prometheus (`metrics_path`).
2. **Pas d'API de requête Prometheus ni Loki** (`/api/v1/query`, `/loki/api/v1/query`…) : l'appliance ne stocke pas de séries. **Aucune réception** (`/api/v1/write`, `/loki/api/v1/push`) : le push est toujours sortant.
3. **Jamais relayés** : interface, `/-/reload`, `/-/support`, `/debug/pprof` d'Alloy.
4. **Journaux envoyés** : liste fermée de sources, choisie par l'exploitant ; aucun secret ; le journal d'audit local reste la référence.
5. **S3** : archivage de la télémétrie (journaux, métriques, traces). Le composant d'Alloy est expérimental en amont : l'étude du module dit s'il est assez fiable, ou s'il faut une autre voie. À distinguer de la **sauvegarde de la configuration et des secrets** vers S3 avec Object Lock, fonction du socle (ADR-0017), qui ne dépend pas de ce module optionnel.
6. **Droit du compte de collecte** : lecture des métriques seulement, aucune autre route ; un compte par collecteur, révocable seul. Avec les politiques d'accès (ADR-0028).
7. **Renouvellement** : par la CLI ou un outil de l'exploitant, avec le certificat encore valable, bien avant l'échéance ; un certificat expiré demande une nouvelle inscription. À concevoir avec les comptes de service (cloisonos#47).
8. **Mode allégé sans authentification** (à l'étude, demande du porteur) : désactivé par défaut ; rien de plus que l'état minimal de `/api/v0/status` (nœud joignable, état de chaque composant clé), au format Prometheus. Ni charge, ni trafic, ni version, ni nom de tunnel : la charge en direct dirait à un attaquant si son attaque porte. Un certificat ou un jeton invalide donne `401`, jamais ce mode.
9. **Traces** : aucun service de CloisonOS n'en émet aujourd'hui ; ce qu'ils doivent émettre est à définir, sans secret ni contenu de requête.
