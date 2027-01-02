# Référentiel des routes de l'API

Référentiel parent de toutes les intégrations ([ADR-0038](../decisions/ADR-0038-api-reference-contract-first.md)) : CLI, interface web, console, `cloison-init`, provider Terraform/OpenTofu, collection Ansible. **Toute évolution d'une intégration met d'abord ce référentiel à jour.**

**Règle de travail pour toute route ajoutée, modifiée ou retirée** (ADR-0038, révision du 2026-12-27, DÉCIDÉ) :
1. **Déclaration** dans ce référentiel, avec son statut, avant ou dans la même PR que le code.
2. **Impact sur l'interface web et la CLI** : évalué et noté dans la table de correspondance (§ 10), y compris « aucun », avec la raison.
3. **Provider Terraform/OpenTofu et collection Ansible** : prise en charge prévue si la route les concerne (ressource, source de données, module), notée au § 10 ; sinon « non concerné », avec la raison. Le travail dans leurs dépôts fait l'objet d'un ticket lié.
4. **Jeu d'attaques** : cas ajoutés au jeu du banc (`bin/attaque-api`, lab#19) pour la route (révision du 2026-12-27 d'ADR-0038).

État au 2026-12-27 : révision A32 arbitrée par le porteur ; code de `cloisonos` mis en conformité par cloisonos#46 (jalon J1 : préfixe, erreurs RFC 9457, désignation, tailles des corps) ; spécification OpenAPI 3.1 produite depuis le code et test de conformité en CI (cloisonos#45, § 5). Statuts : **implémentée** (dans le code, conforme), **à adapter** (dans le code, à mettre en conformité avec la révision), **DÉCIDÉ** (arbitré, pas encore codé), **PROPOSÉ** (à réviser). Les numéros A32.n renvoient à la révision.

## 1. Désignation des objets (A32.1 à A32.5, DÉCIDÉ)
1. **Trois formes, acceptées partout** (API, CLI, web) pour désigner un objet dans son parent :
   - le **nom**, unique dans son parent et **modifiable** : renommer ne détruit jamais l'objet ; il sert aux interventions rapides (incidents, tickets) ;
   - l'**UUID v7** (RFC 9562), **invariant** : c'est la clé des états Terraform/OpenTofu et des automatismes ;
   - l'**identifiant numérique**.
2. **UUID en forme longue** (36 caractères, avec tirets) **ou courte** (32 caractères hexadécimaux) en entrée ; les réponses rendent toujours la forme longue, en minuscules.
3. **Noms** : 31 caractères au plus (un nom ne peut donc pas ressembler à un UUID court, et tient dans un nom de table pf) ; minuscules, chiffres, `-` et `_` (non réservés de la RFC 3986) ; commence par une lettre (jamais entièrement numérique). **Mots réservés**, refusés comme noms : `automatic`, `status` et les noms des sous-collections. Liste implémentée (cloisonos#46), CONFIRMÉE le 2026-12-27 (porteur) et extensible : `automatic`, `status`, `enclaves`, `interfaces`, `tunnels`, `clients`, `perimeters`, `bindings`, `service-accounts`, `certificates` ; `issuers` s'y ajoute avec les autorités de nomades (§ 8 ter.4) ; à compléter avec toute collection nouvelle.
4. **Identifiant numérique** : sur 16 bits (0 à 65 535) pour les objets qui portent une ancre pf (Enclaves, tunnels, Perimeters), sur 32 bits pour les autres (clients nomades, comptes de service). **Réutilisable**, et **fixé seulement à la création** : attribué par l'API, ou choisi par le client dans le `POST` ; jamais modifiable ensuite. Avant la réutilisation d'un identifiant, l'API vérifie que les ancres et les tables pf de l'objet supprimé ont disparu.
5. **Renommage** : les ancres pf reposent sur les identifiants et ne changent pas ; l'alias pf dont le nom dérive de celui de l'objet est rechargé de façon atomique, et l'audit trace l'ancien et le nouveau nom.

**Mise en œuvre** (cloisonos#46, paquet `internal/naming`, commun à l'API et à ses clients Go) :
- points 1 à 3 **implémentés** pour la désignation dans les chemins (routes `automatic`) : nom, UUID long ou court, identifiant numérique ; désignation illisible → `400 invalid_reference`, mot réservé → `400 reserved_name`, avec le paramètre fautif (`errors[].parameter`) ; objet inconnu → `404`. UUID : **insensibles à la casse en entrée** (RFC 9562 § 4 ; DÉCIDÉ le 2026-12-27, porteur), réponse toujours en forme longue minuscule ;
- point 4 : bornes **implémentées** dans la désignation (0 à 65 535 pour les Enclaves et les tunnels ; décimal sans zéro de tête) ; attribution, choix par le client et réutilisation : avec les routes de déclaration (§ 8) ;
- règles de nom **implémentées** à la lecture de la déclaration `cloison:` par `cloison-init` (noms d'Enclaves et de tunnels) ; à la déclaration par l'API : avec les routes de déclaration (§ 8). Le nom affiché d'un tunnel déjà appliqué qui ne suit pas ces règles ne le désigne pas ;
- point 5 : avec `PATCH` (§ 8).

**Casse des valeurs reçues** (DÉCIDÉ le 2026-12-27, porteur) : l'insensibilité à la casse est admise pour certaines valeurs, pour ne pas compliquer les automatisations et les intégrations : les UUID (implémentée), et d'autres valeurs à examiner champ par champ (par exemple les valeurs d'en-têtes comme `CloisonOS-API-Force-Create: true`, implémentée ; énumérations : à décider avec la spécification OpenAPI). Les **noms d'objets restent en minuscules strictes** (point 3). PROPOSÉ (cloisonos#45) : valeurs d'**énumération** des corps JSON (`transport`, plus tard `role`, `kind`…) **sensibles à la casse**, en minuscules, comme aujourd'hui (`"Cookie"` → `400 invalid_field`) : une liste fermée et un schéma `enum` exact restent sans ambiguïté pour le validateur strict (ADR-0041) et pour les générateurs de clients (provider, collection) ; l'insensibilité reste réservée aux UUID et aux valeurs d'en-têtes.

Exemples, tous équivalents :

```text
GET /api/v0/enclaves/019b59e8-2c41-7e82-8a19-3c7b5d0f2a41/tunnels/019b59e8-2c42-7109-b4d2-6e9a1f8c3b75/automatic
GET /api/v0/enclaves/019b59e82c417e828a193c7b5d0f2a41/tunnels/019b59e82c427109b4d26e9a1f8c3b75/automatic
GET /api/v0/enclaves/edge/tunnels/client-name-tunnel/automatic
GET /api/v0/enclaves/2/tunnels/117/automatic
```

## 2. Routes et versions
| # | Convention | Statut |
|---|---|---|
| A32.6 | Préfixe **`/api/v0/`** ; l'interface web est servie à la racine. `v0` instable jusqu'au MVP (ADR-0038) | **implémentée** (cloisonos#46) : tout chemin sous `/api/` relève de l'API (erreurs RFC 9457, CSP fermée, `no-store`), le reste de l'interface web ; anciennes routes `/v0/…` **retirées sans alias** (DÉCIDÉ le 2026-12-27, porteur : aucune rétrocompatibilité avant la bêta) |
| A32.7 | **Pas de routes courtes** (`/e/…/t/…`), ni dans l'API ni dans la CLI | DÉCIDÉ (abandonné) |
| A32.8 | Collections au pluriel, hiérarchie calquée sur le modèle objet ; appels globaux portés par la collection (`/api/v0/enclaves/automatic`). `automatic` est une vue en lecture seule, pas une collection | DÉCIDÉ |
| — | TLS 1.3 seulement, terminé par l'API dans `system` ; relais L4 dans `mgmt`, en-tête PROXY v2 (ADR-0025 § 5). **Poignée de main en 5 s** (DÉCIDÉ le 2026-12-27, porteur) : une connexion TCP qui n'entame pas ou ne termine pas sa poignée de main TLS est fermée au bout de 5 s, de bout en bout (relais : premier octet du client en 5 s ; API : en-tête PROXY et poignée de main ensemble en 5 s depuis l'acceptation, sans renouvellement) | implémentée ; 5 s : cloisonos#70 |

## 2 bis. Découverte, versions et négociation (DÉCIDÉ 2026-12-27, porteur, A42)
**Pas de redirection** sur la surface de l'API : elle ouvre la porte à des contournements. Seule exception, Flex : voir le point 6.

| Requête | Sans authentification | Avec authentification |
|---|---|---|
| `GET /api` | `404` (rien n'est révélé) | `200` : versions disponibles et leurs révisions |
| `GET /api/v0` | `401` avec `WWW-Authenticate` (RFC 9110) | `200` : routes enfants disponibles, avec un lien vers `openapi.json` |
| `/api/vX` de forme invalide (`/api/vfoo`) | `400 invalid_version` | `400 invalid_version` |
| `/api/vX` de forme valide mais inconnue (`/api/v7`) | `404` | `404 version_not_found` |
| méthode non permise, quelle que soit la route | `405` avec `Allow` | `405` avec `Allow` |
| `Accept` non supporté, quelle que soit la route | `406` | `406` |

1. **Version courte obligatoire** dans le chemin : la majeure (`v0`, puis `v1`, `v2`…), qui désigne la dernière révision de cette version.
2. **Révisions mensuelles** : une révision précise se demande par l'en-tête **`CloisonOS-API-Version`** (§ 2 ter), en complément de la version courte. **La réponse renvoie toujours la version complète servie**, majeure et révision, sous la forme **`v0.2026-12`** (ordre ISO 8601, triable), dans tous les cas :
   - révision demandée et servie : renvoyée telle quelle ;
   - **révision retirée** (CVE ou autre raison) : la réponse vient de la révision supérieure la plus proche, et l'en-tête de la réponse le dit ; `Deprecation` et `Link` vers la note de la base de connaissances l'accompagnent ;
   - révision qui n'a jamais existé, ou mal écrite : `400 invalid_version`.
   Sans en-tête : dernière révision de la majeure.
3. **`Accept`** : `application/json`, `application/problem+json` et `*/*` ; tout autre type : `406` (problem+json). **La version ne passe jamais par `Accept`** (DÉCIDÉ) : pas de type fournisseur, une seule façon de demander une version.
4. **Dépréciation** (DÉCIDÉ) : en-têtes `Deprecation` (RFC 9745) et `Sunset` (RFC 8594), avec `Link` (`rel="deprecation"`, `rel="sunset"`) vers la page de migration de la base de connaissances, pour accompagner les montées de version à partir de `v1` (rien n'est déprécié en `v0`).
5. **`Vary`** (DÉCIDÉ) : réservé à `Accept-Encoding` (compression) et, plus tard, `Accept-Language` (plusieurs langues), plus `CloisonOS-API-Version` sur les seules réponses publiques cachables, comme la liste de révocation (DÉCIDÉ le 2026-12-28, porteur ; avec cloisonos#72) : sans lui, un cache pourrait servir une révision à un client qui en demande une autre. **Jamais `Vary: Origin` : le CORS n'est jamais ouvert** (même origine seulement, durcissement). **Compression** : jamais sur une réponse authentifiée qui porte un secret (jeton de session, `csrf_token`), à cause de l'attaque BREACH ; permise sur les fichiers de l'interface et les réponses publiques. **Verrouillé par des tests** (cloisonos#74 ; unitaires, bout en bout, essai et jeu d'attaques du banc) : aucun en-tête `Access-Control-*` sur aucune réponse, requête préliminaire `OPTIONS` refusée (`405`) sans autorisation CORS, jamais `Vary: Origin`, aucune réponse compressée, `POST /api/v0/session` et `whoami` par cookie compris, même demandées avec `Accept-Encoding: gzip`. Aujourd'hui, aucune réponse n'est compressée ni ne porte `Vary`.
6. **Flex** : `GET /api` venu d'un navigateur (`Accept: text/html`) sera redirigé vers l'interface de documentation **interne** de l'appliance (§ 5.2), quand elle existera ; **d'ici là, `404`** comme en Locked. Les clients JSON gardent toujours le comportement du tableau. Seule redirection admise, propre à Flex.
7. **Casse** : par défaut, les valeurs sont **sensibles à la casse** ; exceptions au cas par cas, justifiées dans ce référentiel (UUID insensibles à la casse en entrée, déjà décidé). Les énumérations des corps JSON sont sensibles à la casse. Les **noms d'en-têtes** sont insensibles à la casse (HTTP) ; la documentation donne leur forme canonique.

## 2 ter. Norme des en-têtes (DÉCIDÉ 2026-12-28, porteur, A43)
1. **En-têtes standard** quand une norme existe (`Authorization`, `Accept`, `Cache-Control`, `Retry-After`, `Vary`, `Deprecation`, `Sunset`, `Link`, `WWW-Authenticate`…).
2. **En-têtes propres à CloisonOS** : `CloisonOS-<DOMAINE>-<Nom>`, jamais `X-` (RFC 6648) ; le nom de produit les rend identifiables par les proxys, répartiteurs, passerelles et sondes de sécurité, sans collision.
   - `CloisonOS-API-*` : l'API ;
   - `CloisonOS-HTTP-*` : réservé (autres intégrations HTTP) ;
   - `CloisonOS-ALLOY-*` : réservé (réécriture par le service web vers une cible interne, ADR-0040).
3. **Renommage** (aucune rétrocompatibilité avant la bêta) :

   | Ancien nom | Nouveau nom |
   |---|---|
   | `X-Force-Create` | `CloisonOS-API-Force-Create` |
   | `X-Force-Delete` | `CloisonOS-API-Force-Delete` |
   | `X-CSRF-Token` | `CloisonOS-API-CSRF-Token` |
   | `X-API-Version` (proposé le 2026-12-27) | `CloisonOS-API-Version` |

4. **Espaces de noms protégés** : à l'entrée, tout en-tête `CloisonOS-*` qu'un client n'a pas à envoyer est refusé (`400 invalid_header`) ; seuls nos propres services posent les en-têtes internes (`CloisonOS-ALLOY-*`…), comme seul le relais émet l'en-tête PROXY v2.

**Mise en œuvre** (cloisonos#74, **implémentée** pour les points 2 à 4 et les en-têtes `API` existants) :
- **renommage sans alias** : API (limite des 64 Kio, CSRF), spécification OpenAPI, interface web (`js/api.js`), tests de bout en bout, essai et jeu d'attaques du banc. Les anciens noms `X-Force-Create`, `X-Force-Delete` et `X-CSRF-Token` restent des en-têtes ordinaires : ni refusés, ni honorés (`X-Force-Create` n'ouvre plus la limite des 64 Kio, `X-CSRF-Token` ne vaut plus jeton : `403 csrf_failed`) ;
- **liste blanche** des en-têtes qu'un client peut envoyer : `CloisonOS-API-Force-Create`, `CloisonOS-API-Force-Delete`, `CloisonOS-API-CSRF-Token`. Tout autre en-tête `CloisonOS-*`, `CloisonOS-HTTP-*` et `CloisonOS-ALLOY-*` compris, reçoit `400 invalid_header`, avec le nom de chaque en-tête fautif dans `errors[].parameter` (64 au plus), **jamais sa valeur** ;
- **précisions** (DÉCIDÉ le 2026-12-28, porteur, cloisonos#74) : un en-tête admis **répété** (deux valeurs de `CloisonOS-API-Force-Create`, quelle que soit la casse du nom) est refusé de même, aucune des deux ne pouvant faire foi ; un nom à **soulignés** (`CloisonOS_API_Force_Create`) relève aussi de l'espace protégé et est refusé, certains intermédiaires confondant `_` et `-` ;
- **`CloisonOS-API-Version`** (DÉCIDÉ le 2026-12-28, porteur, cloisonos#74) : **refusé** (`400 invalid_header`) tant que cloisonos#72 ne sert pas les révisions, plutôt qu'admis sans effet : un client qui demande une révision ne doit jamais croire qu'elle lui est servie (point 2 du § 2 bis : la réponse dit toujours la version servie), et rien n'est ignoré en silence (ADR-0041). cloisonos#72 l'ajoute à la liste blanche avec son traitement ;
- **ordre** : sur tout chemin (API et interface web), après le contrôle des tailles (`413`, A32.20) et avant l'appliance non initialisée (`503 not_initialized`), le routage et l'authentification.

## 3. Méthodes (A32.9 à A32.13, DÉCIDÉ)
| Méthode | Sur | Effet |
|---|---|---|
| `GET` | collection ou objet | lecture |
| `POST` | collection | création d'un objet ; ou de **plusieurs** (corps `{"items": [...]}`, ADR-0041), de façon **atomique** (tout ou rien), avec l'en-tête **`CloisonOS-API-Force-Create: true`** et une ACL dédiée |
| `PUT` | objet | remplacement entier de l'objet, idempotent (voie de Terraform) |
| `PATCH` | objet | modification partielle (renommage, description), **JSON Merge Patch** (RFC 7396) |
| `DELETE` | objet | suppression |
| `DELETE` | collection | suppression groupée, avec l'en-tête **`CloisonOS-API-Force-Delete: true`** et une ACL dédiée |

- **Opérations groupées** (A32.13) : en-têtes `CloisonOS-API-Force-Create` et `CloisonOS-API-Force-Delete`, plutôt qu'un champ dans le corps, pour que les politiques d'accès les filtrent facilement, avec une condition d'adresse source (ADR-0028). Le relais de `mgmt` travaille au niveau 4 : ce filtrage se fait **dans l'API**, par le moteur de politiques. Une validation à blanc liste ce qui serait créé ou supprimé ; chaque opération groupée émet une alerte d'audit.
- **Concurrence** (A32.18) : `ETag` sur chaque objet ; `If-Match` obligatoire pour `PUT`, `PATCH` et `DELETE` ; `412` en cas de conflit.

## 4. Principes REST (A32.14 à A32.20, DÉCIDÉ)
| # | Principe | Mise en œuvre |
|---|---|---|
| A32.14 | Sans état | Chaque requête porte son authentification. mTLS des automates : sans état. Session humaine : jeton gardé côté serveur pour la révocation (exception admise) ; sessions propres à chaque nœud d'un cluster |
| A32.15 | Mise en cache | Réponses authentifiées en `no-store` (données sensibles) ; `ETag` et `If-None-Match` → `304` pour revalider sans rien stocker chez un intermédiaire ; ressources publiques (liste de révocation) cachables avec `max-age` |
| A32.16 | Système en couches | Relais L4 et PROXY v2 ; le client ignore l'intermédiaire |
| A32.17 | Interface uniforme | Forme d'une ressource : `id`, `uuid`, `name`, `spec` (inscriptible), `status` (lecture seule), `meta` (`version`, `created_at`, `updated_at`, `managed_by`). `?dry_run=true` sur toute écriture (`plan` de Terraform, mode `check` d'Ansible). Secrets en écriture seule (la lecture rend `"set": true`). Erreurs **RFC 9457** (`application/problem+json`) avec un `code` stable et la liste des champs fautifs. Champs en `snake_case`, dates RFC 3339 UTC, durées ISO 8601 (`PT15M`), binaire en base64url ; durées en secondes **révisé le 2026-12-27** (porteur, [ADR-0041](../decisions/ADR-0041-strict-json-validation.md)) |
| A32.19 | Pagination et filtrage | `?limit=` (100 par défaut, 1 000 au plus), `?cursor=` (stable malgré les insertions), filtre par champ (`?name=`, `?role=nomad`), `?sort=` ; paramètres en anglais |
| A32.20 | Taille des corps | 4 Kio pour la session, 64 Kio pour un objet, **2 Mio** pour une opération groupée ; **plafond absolu compilé de 2 Mio** sur tout le service web, `413` au-delà (révisé le 2026-12-27, porteur). **Aucun corps de plus de 64 Kio sans en-tête d'opération groupée** (`CloisonOS-API-Force-Create: true` ou `CloisonOS-API-Force-Delete: true`, A32.13) : ce sont ces en-têtes qui ouvrent la limite au-delà de 64 Kio, jusqu'à 2 Mio au plus ; contrôle sur tout le service web, avant le routage et l'authentification ; un en-tête de groupe sur une route qui n'admet pas d'opération groupée n'ouvre rien, la limite de la route s'applique (DÉCIDÉ le 2026-12-27, porteur). La validation de sécurité passe avant tout le reste : `413` avant `503 not_initialized` (DÉCIDÉ le 2026-12-27, porteur). JSON strict : [ADR-0041](../decisions/ADR-0041-strict-json-validation.md). **Implémentée** (cloisonos#46) : `413 payload_too_large` avec `max_bytes` (la limite dépassée) ; refus sur la seule longueur annoncée, sinon lecture coupée à la limite (`Content-Length` absent ou faux compris) ; session à 4 Kio à l'octet près |
| — | Corps JSON stricts ([ADR-0041](../decisions/ADR-0041-strict-json-validation.md)) : `application/json` seul, `charset=utf-8` toléré (`415` sinon) ; analyse I-JSON et champ inconnu (`400 invalid_body`), valeur hors du schéma de la route (`400 invalid_field`), champ fautif en `errors[].pointer`, jamais la valeur ; refus de structure à l'audit (`request.refused`, cause stable) | **implémentée** (cloisonos#66) : un seul point d'entrée, avant tout gestionnaire, qui applique les schémas d'où vient la spécification (§ 5) ; détail et choix proposés dans ADR-0041, « Implémentation » |
| A32.17 (erreurs) | Erreurs RFC 9457 : `application/problem+json`, `{type, title, status, detail, code, errors?, max_bytes?}` ; `code` stable, seul lu par les clients ; `errors[]` : `pointer` (champ du corps, `#/transport`) ou `parameter` (chemin ou requête), avec `detail` ; `WWW-Authenticate`, `Allow`, `Retry-After` conservés. **`type`** (principe DÉCIDÉ le 2026-12-27, porteur) : une erreur qui porte une information sur la nature du problème reçoit le lien de sa page de la base de connaissances, propre à son `code` (base d'URI PROPOSÉE) ; `about:blank` est réservé aux erreurs génériques, sans aucune information complémentaire | **implémentée** (cloisonos#46), codes et types ci-dessous |
| — | En-têtes de sécurité : HSTS, `nosniff`, `no-referrer`, COOP et CORP `same-origin` ; sous l'API : CSP fermée | implémentée |
| — | Interface web : CSP sans `unsafe-inline` ni `unsafe-eval` (`default-src 'none'` ; scripts, styles, images et appels de l'origine seulement ; `form-action 'none'`, `base-uri 'none'`, `frame-ancestors 'none'`, `require-trusted-types-for 'script'`), `X-Frame-Options: DENY`, `Permissions-Policy` ; fichiers en `no-cache` avec `ETag` | DÉCIDÉ (A33, 2026-12-27, porteur ; code : cloisonos#48) |
| — | `405` avec `Allow` sur une route connue, `404` sinon | implémentée (RFC 9457, `Allow` rendu par le routeur : `GET, HEAD`, `DELETE, POST`) |
| — | Audit de chaque écriture, validations à blanc et refus compris, sans secret | DÉCIDÉ (implémentée pour les sessions) |

**Codes stables des erreurs et leur `type`** (implémentés, cloisonos#46, paquet `internal/apiv0`). **Principe DÉCIDÉ** (2026-12-27, porteur) : une erreur porteuse d'informations renvoie dans `type` le lien vers sa page de la base de connaissances en ligne, pour qu'aucune erreur ne reste opaque ni non documentée. Base des URI **PROPOSÉE** : `https://cloison-os.fr/api/problemes/<code>` (chemin exact à caler avec le site). Chaque `code` a sa page ; la table ci-dessous en est la source (publication : ticket du dépôt `website`). Les clients ne lisent que le `code`.

| `code` | Statut | `type` | Sens | Informations renvoyées | Conduite à tenir |
|---|---|---|---|---|---|
| `invalid_body` | 400 | `…/problemes/invalid_body` | corps refusé par l'analyse stricte (ADR-0041) : JSON mal formé ou vide, UTF-8 invalide, octet nul, clé en double, champ inconnu ou interdit, nombre hors des entiers sûrs, racine qui n'est pas un objet, donnée après elle, profondeur, clés ou éléments en trop | `detail` ; `errors[].pointer` : champ fautif, s'il est connu (`#/admin`) ; nom échappé, omis au-delà de 63 octets | corriger le corps selon le schéma de la route ; ne jamais ajouter de champ non prévu (aucun champ inconnu n'est ignoré, ADR-0041) |
| `invalid_field` | 400 | `…/problemes/invalid_field` | valeur refusée par le schéma de la route : type, `null`, longueur, motif, énumération, borne, ou champ obligatoire absent | `errors[].pointer` et `errors[].detail` (règle enfreinte, valeurs admises), pour chaque champ (64 au plus) | corriger la valeur du champ désigné |
| `invalid_parameter` | 400 | `…/problemes/invalid_parameter` | paramètre de requête non admis par la route, mal formé, répété ou de valeur invalide, sur toute route y compris `automatic` | `errors[].parameter` pour chaque paramètre | retirer le paramètre, ou employer ceux que la route documente |
| `invalid_header` | 400 | `…/problemes/invalid_header` | en-tête `CloisonOS-*` qu'un client n'a pas à envoyer (`CloisonOS-HTTP-*`, `CloisonOS-ALLOY-*` réservés ; `CloisonOS-API-Version` tant que #72 n'est pas livré), ou en-tête admis répété (§ 2 ter, A43 ; cloisonos#74) | `errors[].parameter` : nom de chaque en-tête fautif, jamais sa valeur | retirer l'en-tête, ou employer son nom documenté ; aucun intermédiaire ne doit poser d'en-tête `CloisonOS-*` |
| `invalid_reference` | 400 | `…/problemes/invalid_reference` | désignation illisible : ni nom valide, ni UUID, ni identifiant dans ses bornes (§ 1) | `errors[].parameter` (`enclave`, `tunnel`…) et la règle enfreinte | désigner l'objet par son nom, son UUID (forme longue ou courte) ou son identifiant numérique |
| `reserved_name` | 400 | `…/problemes/reserved_name` | mot réservé employé comme nom ou désignation (§ 1) | `errors[].parameter` | choisir un autre nom ; un mot réservé ne désigne jamais un objet |
| `unauthenticated` | 401 | `…/problemes/unauthenticated` | aucune session présentée | en-tête `WWW-Authenticate` | ouvrir une session (`POST /api/v0/session`) et présenter le jeton ou le cookie |
| `invalid_token` | 401 | `…/problemes/invalid_token` | session inconnue, expirée ou fermée | `WWW-Authenticate` avec `error="invalid_token"` ; par cookie : cookie effacé | rouvrir une session |
| `authentication_failed` | 401 | `…/problemes/authentication_failed` | identifiants refusés ; le motif n'est jamais dit (compte, phrase, second facteur, groupe) | aucune, à dessein (réponse indistincte, délai plancher de 1,5 s) | vérifier compte, phrase de passe et code ; après 10 échecs en 5 min : `too_many_attempts` ; le compte initial n'a pas accès à l'API (console seulement) |
| `read_only` | 403 | `…/problemes/read_only` | objet que l'API ne modifie pas : alias en lecture seule, lien entre Enclaves, Perimeter `default` (J4) | `detail` | modifier l'objet parent, ou un autre objet |
| `csrf_failed` | 403 | `…/problemes/csrf_failed` | écriture par cookie sans jeton anti-CSRF valable (§ 6.1) | `detail` ; événement d'audit `session.csrf_refused` | joindre `CloisonOS-API-CSRF-Token` (rendu à l'ouverture et par `whoami`) ; recharger la page de l'interface |
| `not_found` | 404 | `about:blank` | route ou objet inconnu (générique) | aucune | vérifier le chemin (préfixe `/api/v0/`) et la désignation de l'objet |
| `method_not_allowed` | 405 | `about:blank` | méthode non admise sur une route connue (générique) | en-tête `Allow` | employer une méthode de `Allow` |
| `precondition_failed` | 412 | `…/problemes/precondition_failed` | objet modifié depuis sa lecture : `If-Match` ne porte pas son `ETag` | `detail` | relire l'objet, puis recommencer |
| `payload_too_large` | 413 | `…/problemes/payload_too_large` | corps au-delà de sa limite (A32.20) | `max_bytes` (limite dépassée) ; en HTTP/1.1, `Connection: close` : la réponse part complète, puis le reste du corps est lu et jeté (jamais au-delà du plafond absolu de 2 Mio, ni plus de 2 s) avant la fermeture, pour que le client lise la réponse au lieu d'une connexion coupée en plein envoi (cloisonos#70) | réduire le corps ; au-delà de 64 Kio, seule une opération groupée (`CloisonOS-API-Force-Create` ou `CloisonOS-API-Force-Delete`) est admise, jusqu'à 2 Mio |
| `unsupported_media_type` | 415 | `…/problemes/unsupported_media_type` | corps d'un autre type que `application/json`, ou autre paramètre que `charset=utf-8` | `detail` | envoyer `Content-Type: application/json` |
| `precondition_required` | 428 | `…/problemes/precondition_required` | modification sans `If-Match` | `detail` | joindre l'`ETag` de l'objet lu |
| `too_many_attempts` | 429 | `…/problemes/too_many_attempts` | trop d'échecs de connexion, par origine ou par compte | en-tête `Retry-After` (secondes) | attendre le délai ; si les échecs ne viennent pas de vous, alerter l'exploitant (audit `session.limited`) |
| `auth_unavailable` | 503 | `…/problemes/auth_unavailable` | vérification des identifiants indisponible (`cloison-authd`) | `detail` | réessayer plus tard ; l'exploitant vérifie `cloison-authd` à la console |
| `enclaves_unavailable` | 503 | `…/problemes/enclaves_unavailable` | état des Enclaves absent, d'un autre démarrage, illisible ou invalide (§ 8) | `detail` | vérifier à la console la création des Enclaves ; la cause est au journal (`status.changed`) |
| `config_unavailable` | 503 | `…/problemes/config_unavailable` | configuration réseau indisponible, ou non enregistrée : rien n'a été modifié | `detail` | réessayer ; l'exploitant vérifie l'état des Enclaves |
| `not_initialized` | 503 | `…/problemes/not_initialized` | appliance non initialisée : compte initial pas encore créé (B29) | en-tête `Retry-After: 30` | créer le compte initial sur la console de l'appliance ; l'API s'ouvre d'elle-même, sans redémarrage |

Les codes de J4 (`409`) sont au § 8 ter.1 ; ils rejoindront cette table avec leur code.

Exemple :

```http
HTTP/1.1 503 Service Unavailable
Content-Type: application/problem+json
Retry-After: 30

{"type":"https://cloison-os.fr/api/problemes/not_initialized","title":"Service Unavailable","status":503,"detail":"Appliance non initialisée : le compte initial se crée sur la console.","code":"not_initialized"}
```

Réponses existantes et ADR-0041 (dates RFC 3339 UTC, durées ISO 8601, binaire en base64url, racine objet) : les réponses touchées par cloisonos#46 sont conformes ; aucune ne rend de durée ni de binaire dans son corps (`expires_at`, `time`, `resolved_at` : dates RFC 3339 UTC ; `Retry-After` reste un en-tête HTTP en secondes).

## 5. Documentation (A32.21, A32.22, DÉCIDÉ)
- Spécification **OpenAPI 3.1** dans le dépôt `cloisonos`, servie à `/api/v0/openapi.json` en Flex comme en Locked, après authentification ; test de conformité en CI (ADR-0038). **Implémentée** (cloisonos#45) :
  - fichier [`apispec/openapi.json`](https://github.com/Cloison-OS/cloisonos/blob/main/apispec/openapi.json), versionné, embarqué dans `cloison-apid` et servi tel quel (`GET /api/v0/openapi.json`, § 7) ;
  - **produit depuis le code Go**, jamais écrit à la main (`go generate ./apispec`, bibliothèque standard seulement) : une seule table des routes, celle qu'enregistre le routeur, et des **schémas déclarés en Go à côté des types** (contraintes par champ : motif, bornes, énumération, format ; objets fermés), conformément à ADR-0041 (mise en œuvre, point 5). Ces déclarations sont celles qu'applique le validateur strict (cloisonos#66) ;
  - contenu : routes du § 7 sous `/api/v0/`, désignation (nom, UUID long ou court, identifiant, motifs et mots réservés), corps stricts (`additionalProperties: false`, dates `date-time`), erreurs RFC 9457 (schéma `Problem`, une variante par `code` avec son `type` et son statut, `errors[]`, `max_bytes`), en-têtes `Retry-After`, `WWW-Authenticate`, `Allow`, `Set-Cookie`, sécurité (jeton Bearer ; cookie `__Host-cloison-session` avec `CloisonOS-API-CSRF-Token` sur les méthodes non sûres ; mTLS déclaré, pas encore accepté), tailles des corps et en-têtes d'opération groupée. L'interface web (`GET /` et ses fichiers) reste **hors** de la spécification ;
  - test de conformité (CI) : fichier identique à celui que produit le générateur ; document OpenAPI 3.1 valide (contrôle structurel écrit pour le projet) ; routes enregistrées et routes de la spécification identiques ; codes, `type` et statuts identiques à ceux du code ; toute réponse rendue par les tests déclarée pour sa route.
  - **La spécification fait foi pour les schémas** (champs, types, contraintes) ; ce référentiel, pour les statuts, les arbitrages et la correspondance avec les clients (ADR-0038).
- ~~Interface de documentation servie par l'API, à `/api/docs`~~ → **remplacé** le 2026-12-27 (§ 5.2) : documentation en ligne seulement. Ancien texte : en fichiers statiques vendorisés, sans CDN, sous CSP stricte, **compilée en Flex seulement**. Caddy n'est nécessaire nulle part : le WAF repose sur HAProxy, Coraza et CrowdSec. Compatibilité de l'outil avec une CSP sans contenu en ligne : à vérifier. **Non intégrée** : choix de l'outil à arbitrer (ci-dessous).

### 5.1 Interface de documentation : évaluation (cloisonos#45, 2026-12-27) — **tranché**, voir 5.2
Critères : la CSP de l'interface web (A33 : `script-src 'self'`, `style-src 'self'`, sans `unsafe-inline` ni `unsafe-eval`, `require-trusted-types-for 'script'`), fichiers vendorisés sans CDN ni police externe, taille, licence, dépendances transitives (ADR-0013 : chaque dépendance admise au cas par cas), maintenance, et la décision « aucun framework externe » de l'interface web (ADR-0039). Constats tirés de la documentation et des tickets des projets, **à confirmer sur pièce** avant tout choix (essai sous la CSP réelle, en mode `report-only`).

| Outil | CSP stricte | Trusted Types | Taille, licence | Dépendances, maintenance | Hors ligne |
|---|---|---|---|---|---|
| **Swagger UI** (`swagger-ui-dist`) | non sans écart : signalements récurrents d'un `new Function` dans le paquet assemblé (`unsafe-eval`), ticket amont sur les scripts et styles en ligne ouvert depuis des années | non : React et rendu du Markdown par `innerHTML` (DOMPurify) ; il faudrait une politique `default`, qui affaiblit la protection | ≈ 1,5 Mio de JavaScript assemblé ; Apache-2.0 | React, Redux, Immutable, client HTTP, etc., embarqués ; projet actif (SmartBear) | oui, fichiers statiques ; « Try it out » appelle l'API depuis la page |
| **Redoc** (standalone) | non sans écart : styled-components injecte des styles en ligne (`style-src 'unsafe-inline'` ou nonce), page générée avec script en ligne | non : Markdown rendu par `innerHTML` | ≈ 1 Mio ; MIT | React, MobX, styled-components, marked, etc. ; maintenance ralentie au profit de l'offre commerciale de l'éditeur | oui ; lecture seule, sans « Try it out » |
| **Scalar** (`@scalar/api-reference`) | non : sa documentation indique que `style-src` exige `'unsafe-inline'` (« a strict, nonce-only `style-src` is not possible today ») et que le script d'initialisation demande un nonce ou un hash | non documenté | plusieurs Mio ; MIT | Vue et un client d'API complet ; publications très fréquentes (surface et suivi de version élevés) ; chargement par CDN par défaut, polices externes à désactiver | possible, à vendoriser ; non documenté |
| **Rendu minimal écrit pour le projet** | **oui** : modules ES servis par l'API, aucune ligne en ligne, aucun `eval` | **oui** : texte seulement (`textContent`), comme le reste de l'interface | quelques dizaines de Kio ; BSD-2-Clause | **aucune** ; même code et mêmes tests que l'interface web | oui |

**Recommandation (PROPOSÉ)** : **rendu minimal écrit pour le projet**, en lecture seule : liste des routes par étiquette, paramètres et leurs motifs, schémas des corps et des réponses (arbre des propriétés, contraintes), erreurs par statut avec leur `code` et le lien de leur page (`type`), exemples. Les trois outils exigent un écart à la CSP de l'interface (au moins `style-src 'unsafe-inline'`, souvent davantage) et à Trusted Types, embarquent un framework et des centaines de dépendances transitives à admettre une à une (ADR-0013), contre la décision « aucun framework externe » (ADR-0039). Le besoin réel est modeste (consulter les schémas d'une API d'une dizaine de routes, puis d'une quarantaine au MVP) ; les intégrateurs disposent du fichier `openapi.json` pour leurs propres outils, hors de l'appliance. Pas de « Try it out » : la CLI et `curl` le couvrent, sans ouvrir d'appels depuis une page de documentation. Si un outil tiers était malgré tout retenu, Swagger UI est le plus répandu, mais aucun ne fonctionne sous la CSP actuelle sans affaiblissement.

**Points à arbitrer** (porteur) :
1. Outil : rendu minimal (recommandé), ou outil tiers avec un écart de CSP limité à `/api/docs` (à décrire et justifier).
2. **Chemin** : tout `/api/…` relève de l'API, sous CSP fermée (`default-src 'none'`) et en `no-store` (A32.6) ; une page à `/api/docs` y ferait exception. PROPOSÉ : servir l'interface de documentation **avec l'interface web**, sous sa CSP (par exemple `/docs/api`, Flex seulement), la spécification restant lue par la page à `/api/v0/openapi.json` avec la session par cookie ; ou garder `/api/docs` comme seule exception déclarée.
3. Accès : page statique publique comme le reste de l'interface (la spécification, elle, exige une session), ou page servie seulement après connexion.

### 5.2 Décision (DÉCIDÉ 2026-12-27, porteur, A41)
1. ~~Aucune interface de documentation dans l'appliance, ni en Flex ni en Locked~~ (révisé le 2026-12-28, point 3) : pas de `/api/docs` ; en Locked, aucune. La documentation de l'API est **en ligne**, sur le site (`https://cloison-os.fr`), en pages générées depuis la spécification de chaque version publiée, en lecture seule (Cloison-OS/website#9).
2. **Rendu écrit pour le projet**, avec notre propre bibliothèque de composants, sans outil tiers (Swagger UI, Redoc, Scalar écartés), comme pour l'interface web (ADR-0039).
3. **Révision du 2026-12-28 (porteur)** : en **Flex**, une interface de documentation **interne** sera développée plus tard, sur le même socle que la version en ligne ; elle n'utilise **que la véritable API de l'appliance**, avec la session et le CSRF de l'utilisateur, **sans aucun Service Worker** sur l'origine de l'appliance (un Service Worker y intercepterait durablement les vrais appels à `/api`) : `worker-src 'none'` dans la CSP, jamais d'en-tête `Service-Worker-Allowed`. **Locked** : aucune interface. **En ligne** seulement : démonstration interactive par un **Service Worker écrit pour le projet** (pas de bibliothèque tierce), qui répond aux appels vers une appliance fictive à partir d'un petit jeu de données (Cloison-OS/website).

## 6. Authentification (A32.23, DÉCIDÉ)
| Mode | Statut |
|---|---|
| **Session humaine** : `POST /api/v0/session` (compte local + TOTP ou code de secours), jeton `Bearer` de 15 min (60 min au plus), seule son empreinte SHA-256 est gardée ; groupe `cloison-admin` seulement, compte initial refusé (ADR-0018). Échecs indistincts, délai plancher de 1,5 s, 10 échecs par 5 min par origine et par compte, `429` avec `Retry-After`. **Compter, puis vérifier** : chaque essai est réservé (compté d'avance comme un échec) avant sa vérification, si bien qu'aucun essai au-delà de la limite n'atteint `cloison-authd`, même en rafale simultanée ; un succès rend la réservation de l'origine et efface le compteur du compte, `cloison-authd` indisponible ne compte rien. Aucune exclusion par adresse source (DÉCIDÉ le 2026-12-27, porteur : on bloque, la console reste le recours) | implémentée ; réservation : cloisonos#70 |
| **Session de l'interface web** : même route, transport `cookie` (§ 6.1) | DÉCIDÉ (A33, 2026-12-27, porteur ; code : cloisonos#48) |
| **Automates** (Terraform, Ansible, collecteurs) : certificat client mTLS de 24 h au plus, émis à un compte de service par l'intermédiaire « identités » | DÉCIDÉ |
| **Terraform et Ansible lancés par un opérateur** : sa session humaine, ouverte par la CLI, 60 min au plus, durée demandée à la connexion (ADR-0018, révision du 2026-12-28 ; cloisonos#78) | DÉCIDÉ |
| **Pipelines CI** : jeton OIDC de la plateforme, sans secret stocké | DÉCIDÉ, après le MVP |
| **`cloison-init`** : par le socket local, avec une identité valable jusqu'à la fin de l'initialisation ; mêmes routes et mêmes validations que les autres clients | DÉCIDÉ |
| **RBAC par Enclave** : après le MVP ; dans le MVP, `cloison-admin` a tous les droits | DÉCIDÉ |

### 6.1 Transport de la session humaine : jeton ou cookie (DÉCIDÉ 2026-12-27, porteur, A33)
L'interface web a besoin d'une session que ses scripts ne peuvent pas lire. Elle n'a pas de route à elle (ADR-0038) : le client choisit le **transport** de la session à l'ouverture, sur la route commune.

1. **Champ `transport` de `POST /api/v0/session`** : `bearer` (défaut, comportement inchangé : la CLI n'envoie rien de plus) ou `cookie`. Toute autre valeur : `400`, sans interroger `cloison-authd`.
   Un corps mal formé (ADR-0041), champ absent, vide ou au-delà de sa borne compris, reçoit de même `400` avant le compteur d'échecs, sur sa seule forme : la réponse est la même que le compte existe ou non. Un corps bien formé garde le `401` indistinct et le délai plancher (**implémentée**, cloisonos#66).
2. **Transport `cookie`** : la réponse ne contient **pas** le jeton de session. Il est posé dans le cookie **`__Host-cloison-session`** : `Secure`, `HttpOnly`, `SameSite=Strict`, `Path=/`, sans `Domain`, `Max-Age` égal à la durée restante de la session (15 min par défaut, 60 au plus, non renouvelable). Le corps rend `csrf_token` à la place de `token`.
3. **Jeton anti-CSRF** : dérivé du jeton de session (HMAC-SHA-256), sans rien conserver de plus côté serveur ; le connaître ne donne pas le jeton de session. `GET /api/v0/whoami` le rend aussi quand la session est portée par le cookie, pour une page rechargée ; une autre origine ne peut pas lire cette réponse (aucun en-tête CORS).
4. **Écritures authentifiées par cookie** : toute méthode qui n'est pas sûre (autre que `GET`, `HEAD`, `OPTIONS`) exige l'en-tête **`CloisonOS-API-CSRF-Token`** ; absent ou faux : `403`, code `csrf_failed`, événement d'audit `session.csrf_refused`. Le jeton Bearer n'y est pas soumis : le navigateur ne le joint pas de lui-même.
5. **Priorité** : si l'en-tête `Authorization` est présent, lui seul compte et le cookie est ignoré.
6. **Fermeture** : `DELETE /api/v0/session` efface le cookie (`Max-Age=0`) ; une requête portant un cookie inconnu ou expiré reçoit `401` et l'effacement du cookie.
7. **Ouverture de session forgée** depuis une autre origine : écartée par le type `application/json` exigé, qui impose une requête préliminaire CORS, à laquelle l'API ne répond jamais favorablement.
8. **Audit** : `session.opened` porte le transport (`transport=bearer` ou `cookie`).

Le compte initial reste refusé quel que soit le transport (groupe `cloison-admin` seulement). Hors de cet arbitrage : un contrôle supplémentaire de `Sec-Fetch-Site` (non retenu à ce stade) et le sort de ce transport quand SSO et passkeys arriveront (cloisonos#11).

## 7. Routes implémentées (conformes à la révision A32, cloisonos#46)
Erreurs au format RFC 9457 (§ 4) sur toutes ces routes. L'ancien chemin est **retiré sans alias** (`404`).

| Méthode et chemin | Ancien chemin (retiré) | Rôle | Réponse |
|---|---|---|---|
| `POST /api/v0/session` | `/v0/session` | ouvre une session : `{user, password, code, transport?}` (§ 6.1, A33) | `201` `{token, expires_at, second_factor, recovery_codes_left?}` ; `401` indistinct ; `429` ; `503 auth_unavailable` si `cloison-authd` est indisponible ; `400`, `413` (4 Kio), `415`. Transport `cookie` (A33) : `Set-Cookie`, et `csrf_token` à la place de `token` |
| `DELETE /api/v0/session` | `/v0/session` | ferme la session | `204`. Par cookie (A33) : `CloisonOS-API-CSRF-Token` exigé (`403` sinon), cookie effacé |
| `GET /api/v0/whoami` | `/v0/whoami` | identité de la session | `200` `{user, second_factor, recovery_codes_left?, expires_at}`  ; par cookie (A33) : `csrf_token` en plus |
| `GET /api/v0/status` | `/v0/status` | état de l'appliance (A38.2, ci-dessous) : **publique**, état minimal ; détail avec une session | sans session : `200` ou `503` `{status, name, components: {dns, ntp}}`, ou `204` ; avec une session, en plus : `{product, version, flavor, freebsd, time, time_sync, dns: {state, probe}, machine_id?, vm_uuid?}` ; `401` si la session présentée n'est pas valable |
| `GET /api/v0/enclaves/automatic` | `/v0/automatic` | tous les objets automatiques (ADR-0034) ; en J3, aussi les règles indispensables de la plateforme et les classes d'adresses, filtrage Ethernet compris, avec leur ordre et leur raison d'être (ADR-0037) | `200` `{parents: [...]}` |
| `GET /api/v0/enclaves/{enclave}/automatic` | `/v0/enclaves/{enclave}/automatic` | ceux d'une Enclave, désignée par nom, UUID ou identifiant (§ 1) | `200`, `400` (`invalid_reference`, `reserved_name`), `404` |
| `GET /api/v0/enclaves/{enclave}/tunnels/{tunnel}/automatic` | `/v0/enclaves/{enclave}/tunnels/{tunnel}/automatic` | ceux d'un tunnel, même désignation | `200`, `400`, `404` |
| `GET /api/v0/openapi.json` | — (nouvelle, cloisonos#45) | spécification OpenAPI 3.1 de l'API (§ 5), Flex comme Locked ; fichier versionné, servi à l'octet près | `200` (`application/json`, `no-store`) ; `401` sans session (`unauthenticated`, `invalid_token`) ; `HEAD` admis, `405` sinon ; session par jeton ou par cookie (lecture : sans `CloisonOS-API-CSRF-Token`) ; mTLS quand il sera accepté |
| `GET /` | — (inchangé) | interface web, CSP stricte. PROPOSÉ (cloisonos#22) : fichiers embarqués dans `cloison-apid` ; `/` rend la page, les autres chemins (`/css/…`, `/js/…`, `/img/…`) sont ceux des fichiers, à l'octet près ; ni liste de répertoire ni redirection | `200`, `304` (`ETag`) ; `404` ; `405` hors `GET` et `HEAD` |

**Appliance non initialisée** (B29, cloisonos#17, DÉCIDÉ le 2026-12-27) : tant que le compte initial n'est pas créé sur la console (marqueur `/var/db/cloison-console/initialized` absent ou douteux), **toute requête**, route inconnue et `GET /` compris, reçoit `503` avec `Retry-After: 30`, avant tout traitement : `cloison-authd` n'est jamais interrogé, aucune session ne s'ouvre. L'API s'ouvre d'elle-même dès que la console pose le marqueur, sans redémarrage. Erreur RFC 9457, `code: not_initialized` (**implémentée**, cloisonos#46). Les clients (CLI, provider, collection, essai lab#10) distinguent ce `503` de celui de `POST /api/v0/session` (`cloison-authd` indisponible, `code: auth_unavailable`) par ce code. Seules exceptions d'ordre : un corps annoncé au-delà de sa limite (A32.20) reçoit `413`, puis un en-tête `CloisonOS-*` non admis `400 invalid_header` (§ 2 ter, cloisonos#74), avant ce contrôle (la validation de sécurité passe avant tout le reste).

**Amendement DÉCIDÉ (A37, 2026-12-27, porteur, cloisonos#48)** : les fichiers statiques de l'interface web (`GET /` et ses fichiers) restent servis quand l'appliance n'est pas initialisée ; toutes les routes de l'API gardent le `503`. Ces fichiers sont publics, identiques pour tous et sans donnée ; les servir n'atteint ni `cloison-authd` ni aucune route. L'interface peut ainsi afficher « Appliance non initialisée : créez le compte initial sur la console », distinct de l'API indisponible, ce qu'elle ne peut pas faire si sa propre page reçoit le `503`.

Un parent d'objets automatiques : `{id, uuid, kind: "tunnel", name, enclave: {id, uuid, name}, any, peers: [{name, addresses, resolved_at, next_resolution_at, failures, stale}], objects: [{kind: "alias"|"rule", name, description, anchor, managed_by, managed_by_id, read_only, entries?}]}`. Désignation : nom, UUID (forme longue ou courte) ou identifiant numérique (**implémentée**, § 1).

**Clients actuels**, adaptés par cloisonos#46 : CLI (cloisonos#34, `internal/apiclient` : chemins de `internal/apiv0`, lecture RFC 9457 par `code`), interface web minimale (cloisonos#22 : `js/api.js`, chemin de base `/api/v0` en un seul endroit, lecture RFC 9457, `not_initialized`), tests de bout en bout (cloisonos#35), essai du banc (`bin/essai-image`, lab).

**Route d'état revue (A38.2, DÉCIDÉ 2026-12-27, porteur ; implémentée, cloisonos#57)**
- **Sans authentification** : état de santé minimal, l'« état global », pour les sondes des passerelles et des répartiteurs de charge et pour l'observabilité : `{"status": "healthy", "name": "<nom court>", "components": {"dns": "healthy", "ntp": "healthy", …}}`. Le nom court seulement, jamais le FQDN ni le port : il dit sur quel nœud une requête est arrivée.
- **Codes** :
  - `200` si l'état global est `healthy` ou `degraded` ;
  - `503` si un composant clé est `unhealthy`, donc seulement pour un défaut du nœud lui-même (critères ci-dessous), **toujours avec le corps JSON** : il distingue ce `503` de celui d'une passerelle ou d'un répartiteur amont, qui n'en a pas (RFC 9110 § 15.6.4) ;
  - **réglable par l'exploitant** : `200` au lieu de `503` pour l'état `unhealthy`, quand une passerelle remplace les `503` par sa propre page, ou pour ne pas sortir du pool un nœud qui répond mais signale un service clé en défaut ;
  - **état minimal désactivable** : la route répond alors `204` sans corps aux requêtes non authentifiées, simple sonde TCP et TLS pour les passerelles et répartiteurs.
- **En-têtes** : `Content-Type: application/json` (sauf `204`), `Cache-Control: no-store` sur toutes les réponses d'état, `Retry-After` avec le `503`.
- **Avec authentification** (session, mTLS), et seulement dans ce cas : en plus, le détail (produit, version, flavor, FreeBSD, heure, DNS, NTP), l'**identifiant de machine** et l'**UUID de la machine virtuelle**.
- Avant l'initialisation : `503 not_initialized` inchangé (A37).
- `Retry-After: 30` avec le `503` (**DÉCIDÉ** 2026-12-28, porteur ; implémenté).

*Précisions de mise en œuvre* (**DÉCIDÉ** 2026-12-28, porteur ; implémentées, cloisonos#57) :
- **Les deux `503`** se distinguent par leur type et leur corps : `application/json` et `components` pour un état `unhealthy` ; `application/problem+json` et `code: not_initialized` avant l'initialisation. Le `503` d'une passerelle n'a ni l'un ni l'autre.
- **Session présentée mais non valable** (jeton ou cookie inconnu, expiré ou fermé ; en-tête `Authorization` vide ou d'un autre schéma) : `401`, comme sur toute autre route, jamais l'état minimal, même quand il est désactivé. Un client qui se croit authentifié ne doit pas prendre l'état minimal pour le détail (« rien n'est ignoré en silence », ADR-0041), et le § 6.1, point 6, l'exige déjà du cookie.
- **Les codes valent aussi avec une session** : `503` avec le détail si l'état est `unhealthy`. L'état minimal désactivé ne change rien aux requêtes authentifiées.
- **Champs du détail** : `machine_id` (`/etc/machine-id`, 32 chiffres hexadécimaux) et `vm_uuid` (UUID SMBIOS), absents s'ils sont inconnus. FreeBSD tire son identifiant de machine de l'UUID SMBIOS quand l'hyperviseur en donne un : les deux ont alors la même valeur, et sont gardés tous les deux.
- **Un `503` désigne le nœud lui-même.** `unhealthy` est réservé à un défaut local. Une panne extérieure (résolveurs DoT, serveurs NTS, réseau amont) donne au pire `degraded`, donc `200`, quelle que soit sa durée : tous les nœuds la voient en même temps, et un `503` les sortirait tous du pool pour une panne qu'aucun d'eux ne peut corriger.
- **Composants**, tous **clés**. Aucun composant n'est déclaré sans mesure réelle :

  | Composant | Mesure | `healthy` | `degraded` | `unhealthy` |
  |---|---|---|---|---|
  | `dns` (ADR-0031) | nom sondé, par le résolveur local ; sans réponse, `localhost` sans récursion, que le résolveur sert lui-même | réponse validée par DNSSEC | réponse non validée ; `SERVFAIL`, refus ou silence sur le nom sondé, le résolveur local répondant ; résolveur local muet depuis moins de 2 min | résolveur local muet (arrêté, port fermé, bloqué) depuis 2 min |
  | `ntp` (ADR-0030) | synchronisation tenue par le noyau ; connexion au socket d'observation du démon de temps (ntpd-rs) | horloge synchronisée, démon en marche | horloge non synchronisée, même longtemps, ou état inconnu ; démon arrêté depuis moins de 2 min | démon de temps local arrêté depuis 2 min |
  | `enclaves` (ADR-0025, cloisonos#38 ; avec une session seulement, absent d'une image sans Enclaves) | état écrit par l'outil de création | toutes en place | échec depuis moins de 2 min ; état périmé, invalide, incomplet ou disparu | au moins une Enclave en échec depuis 2 min |

  **État global** : `unhealthy` si un composant clé l'est, `healthy` si tous le sont, `degraded` sinon. `enclaves` compte aussi sans session, sans y être nommé : un état `unhealthy` avec `dns` et `ntp` sains laisse deviner une autre panne du nœud (accepté, DÉCIDÉ 2026-12-28).
- **Pourquoi deux requêtes DNS** : quand l'amont est mort, une requête récursive peut elle aussi rester sans réponse ; ce silence ne dit pas où est la panne. `localhost` est une zone locale d'unbound, servie sans récursion ni amont, même amont coupé. Dans le détail, `dns.state` vaut `failing` si le résolveur local répond encore, `unreachable` sinon.
- **Démon de temps** : ntpd-rs ouvre lui-même ce socket à tout utilisateur, en lecture ; `cloison-apid` n'a besoin d'aucun privilège. Le démon est arrêté si le socket n'existe pas ou refuse la connexion. Tout autre échec (accès refusé, délai) ne prouve rien et ne rend jamais `unhealthy`.
- **Un seul délai, 2 min**, sans interruption : il couvre le redémarrage d'un service et l'ordre de démarrage des démons. Une appliance qui démarre est `degraded`, donc `200`, jusqu'à ce que l'heure et le DNS soient établis, quel que soit le temps qu'il y faut.
- **Limites des mesures** :
  - la sonde DNS peut être servie par le cache du résolveur : une panne des résolveurs DoT ne se voit qu'à l'expiration du nom sondé ;
  - un démon de temps figé, dont le socket existe encore, ou qui plante en boucle, relancé aussitôt par `daemon(8)`, n'est pas vu comme arrêté : seule la perte de synchronisation du noyau le signale (`degraded`) ;
  - la perte des serveurs de temps ne se voit que quand le noyau se déclare désynchronisé.
- **Coût borné** : relevés en arrière-plan toutes les 10 s ; une requête lit le dernier, sans sonde. Elle n'atteint pas `cloison-authd`, ne consomme pas la limite des échecs de connexion et ne la révèle pas. Seuls les changements d'état sont audités (`status.changed`).
- **Réglages de l'exploitant**, valeurs fermées, contrôlées au démarrage (toute autre valeur l'empêche). En attendant un magasin de configuration, options de `cloison-apid` posées par `rc.conf` :

  | Réglage | Valeurs | Option de `cloison-apid` | `rc.conf` |
  |---|---|---|---|
  | `status.unhealthy_code` | `503` (défaut), `200` | `-status-unhealthy-code` | `cloison_apid_status_unhealthy_code` |
  | `status.public` | `true` (défaut), `false` (`204`) | `-status-public` | `cloison_apid_status_public` |

| Client | Impact (ADR-0038) |
|---|---|
| Interface web | implémentée : barre d'état, nom court ; page d'état, santé et détail ; un `503` qui porte l'état est affiché, pas traité en erreur |
| CLI | implémentée : `cloison status`, détail authentifié ; `cloison -public status`, état minimal sans session |
| Terraform/OpenTofu | source de données `cloisonos_status` : détail (session ou mTLS) ; un `503` en `application/json` est une réponse (Cloison-OS/terraform-provider-cloisonos#1) |
| Ansible | module `info` : détail (session ou mTLS), même règle (Cloison-OS/ansible-collection-cloisonos#1) |

## 8. Routes du MVP Flex (A32.24, DÉCIDÉ)
Toutes sous `/api/v0/`. Champs détaillés dans la spécification OpenAPI (§ 5), à compléter route par route : chaque route ajoutée y entre par sa déclaration en Go (table des routes, schémas des types), sans quoi le test de conformité échoue.

| Méthode et chemin | Rôle |
|---|---|
| `GET /enclaves`, `GET /enclaves/{enclave}` | Enclaves en lecture seule dans le MVP : `system` (0), `mgmt` (1), `edge` (2), jamais supprimables (ADR-0025) ; `nomad`, si elle est déclarée à l'initialisation (J4, § 8 ter.6) ; création libre après le MVP |
| `GET /interfaces`, `GET /interfaces/{interface}` | interfaces : `uuid`, `name`, `enclave` (`id`, `name`), `status` (`up`, `enclave_link`, `mac`, `addresses`, `selector`, `source`, `observed_at`) ; cases des classes d'adresses (ADR-0037) en J3, toujours rendues avec leur valeur effective |
| `PATCH /interfaces/{interface}` | J3 : cases des classes d'adresses, `block_public_networks`, `block_public_networks_extended`, `block_private_networks`, `block_private_networks_extended` (défaut `false`) et `block_bogon_networks` (défaut `true`) ; champ absent : inchangé. DÉCIDÉ le 2026-12-29 (ADR-0037) |
| `PUT`, `PATCH /interfaces/{interface}` : adresses | J4 : champs, essai et confirmation au [§ 8 ter.2](#8-ter2-adresses-des-interfaces) (DÉCIDÉ le 2026-12-31) ; changer d'Enclave exige un redémarrage dans le MVP |
| `GET /enclaves/{enclave}/aliases`, `GET`, `PATCH /enclaves/{enclave}/aliases/{alias}` | J3 : alias de `system` (`RFC_…`, `NET_…`, `SYS_…`), leurs membres, `shared`, `read_only` ; modification des alias `NET_…` et `SYS_…` modifiables, retour aux valeurs d'origine. DÉCIDÉ le 2026-12-29 (ADR-0037). Noms en majuscules réservés aux alias de la plateforme, par exception au § 1 ; ceux des utilisateurs restent en minuscules |
| `GET`, `POST /enclaves/{enclave}/tunnels` | liste et déclaration ; la déclaration génère et applique les règles automatiques (ADR-0034) et la configuration de `cloison-ikev2d` |
| `GET`, `PUT`, `PATCH`, `DELETE /enclaves/{enclave}/tunnels/{tunnel}` | `spec`, `status` (IKE_SA, CHILD_SA, pairs résolus), remplacement, modification, suppression ; détail au [§ 8 ter.3](#8-ter3-tunnels) |
| `GET`, `POST /enclaves/{enclave}/perimeters` ; `GET`, `PUT`, `PATCH`, `DELETE /enclaves/{enclave}/perimeters/{perimeter}` ; `GET …/automatic` | J4 : Perimeters, version minimale ([§ 8 ter.5](#8-ter5-perimeters), DÉCIDÉ le 2026-12-31) |
| `GET`, `POST /enclaves/{enclave}/tunnels/{tunnel}/clients` | clients nomades : liste ; émission **sur CSR uniquement** (P-384), certificat d'un an signé par l'autorité émettrice de sa population (DÉCIDÉ le 2026-12-27 : pas de génération de clé sur l'appliance, ADR-0026 et ADR-0039) ; pas d'émission si cette autorité est externe (§ 8 ter.4) |
| `DELETE /enclaves/{enclave}/tunnels/{tunnel}/clients/{client}` | révocation immédiate ; motif facultatif `reason`, 255 caractères au plus, gardé à l'audit (DÉCIDÉ le 2026-12-27, A36 : corps JSON facultatif `{reason}` sur le `DELETE`, toléré par RFC 9110 § 9.3.5 ; pas de paramètre d'URL, qui finirait dans les journaux d'accès) |
| `GET /enclaves/{enclave}/tunnels/{tunnel}/clients/{client}/profile` | profil importable par le client Windows |
| `/pki/issuers` et suivantes | J4 : autorités des populations nomades, internes ou externes, et leurs listes de révocation ([§ 8 ter.4](#8-ter4-tunnels-nomades-et-leurs-clients), 2026-12-31). Remplace `GET /pki/crl` : une liste par autorité. La racine n'a pas de route : la CLI l'obtient par la poignée de main (ADR-0018, révision du 2026-12-26) |
| `GET`, `POST /service-accounts`, `DELETE /service-accounts/{account}` | comptes de service des automates |
| `POST /service-accounts/{account}/certificates` | certificat mTLS de 24 h au plus, sur CSR : première demande par un administrateur, puis **renouvellement par le compte lui-même**, avec son certificat encore valable et une nouvelle clé (DÉCIDÉ le 2026-12-28, ADR-0026) |
| `POST /enclaves/{enclave}/tunnels` et suivantes, appelées par `cloison-init` | application de la déclaration `cloison:` : mêmes routes, aucune route propre |

`spec` d'un tunnel : `role` (`site-to-site` ou `nomad`), `transport` (`udp` ou `tcp`, sans repli), `local` (interface de l'Enclave qui porte le tunnel ; adresse IPv4 ou IPv6 à préciser si elle en a plusieurs ; statique, DHCP ou alias ; un lien entre Enclaves, `enclave_link`, est refusé ; DÉCIDÉ le 2026-12-30), `remote` (adresses, préfixes ou noms DNS ; `["*"]` pour le mode ANY, nomade seulement), `port_forward` (port TCP supplémentaire, 0 par défaut), `authentication` (`certificate` par défaut ; `psk`, secret en écriture seule, **refusé pour un nomade et pour un `remote` ANY**, `400 invalid_field`, ADR-0019 et ADR-0034, 2026-12-27), ~~`traffic_selectors`~~ (retiré le 2026-12-30 : `remote_prefixes` et `exposures` sont portés par le Perimeter, ADR-0005), et pour un nomade `pool` (plage d'adresses virtuelles), `dns` (serveurs poussés au client), `limits` (mode ANY, ADR-0034). Profils de pairs (ADR-0008) : après le MVP. `status.paths` : chemins générés, en lecture seule (ADR-0043, DÉCIDÉ le 2026-12-30). **Forme détaillée des champs : § 8 ter.3 et § 8 ter.4**, qui priment.

**Lecture des Enclaves et des interfaces** (cloisonos#38, DÉCIDÉ 2026-12-28, porteur) :
- **Enclave** : `id`, `uuid`, `name`, `status` (`state` : `up`, `failed` ou `unknown` ; `error`, `interfaces`, `observed_at`).
- **`selector`** : sélecteur appliqué, un seul champ parmi `by_order`, `by_name`, `by_mac`, `by_address` (`byOrder`, `byName`, `byMAC`, `byAddress` de `cloison:`). **`source`** : `default`, `declared` ou nom de l'outil ; liste ouverte. Les deux sont absents d'un lien entre Enclaves (`enclave_link: true`).
- **`enclave_link`** : vrai pour un lien entre Enclaves, créé par la plateforme. Il ne dit rien du câble.
- Une valeur inconnue de l'API est absente de la réponse, jamais inventée.
- **Désignation** (§ 1) : Enclave par nom, UUID ou identifiant ; interface par nom ou UUID. Une interface n'a pas encore d'identifiant numérique : `404`.
- **Collections** : paramètres `limit` et `cursor` (§ 4) ; filtres et tri à venir.
- **Aucun constat pour ce démarrage** (pas de fichier d'état, ou fichier d'un démarrage précédent) : `system`, `mgmt` et `edge` à l'état `unknown` ; interfaces : `503 enclaves_unavailable`, jamais une liste vide. Fichier illisible ou invalide : refusé en entier, `503 enclaves_unavailable` partout, car une partie des données vient des jails.
- **UUID sans correspondance** : `404` seulement si l'API connaît les UUID de tous les objets de la collection et, pour une interface, si toutes les Enclaves sont en place ; sinon `503 enclaves_unavailable`. Un client qui a l'UUID pour clé (Terraform) ne doit pas conclure à une suppression.

## 8 bis. Évolutions proposées par l'interface web (A34, A35, 2026-12-27)
| Méthode et chemin | Rôle | Statut |
|---|---|---|
| `GET /audit` | journal d'audit : filtres par période, niveau, événement, compte, origine ; pagination par curseur (A32.19) ; réponse et **export en JSON uniquement** (ADR-0039) ; niveaux alignés sur les priorités syslog : à confirmer | PROPOSÉ |
| `GET /metrics` | métriques du collecteur du socle, formats d'exposition Prometheus texte 0.0.4 et OpenMetrics 1.0.0 (exception au JSON et au `406`), toujours authentifiée ; valeurs instantanées, ni requête ni réception (ADR-0040, révision du 2026-12-28 ; cloisonos#76) | principe DÉCIDÉ, forme PROPOSÉ |
| règles de filtrage (après le MVP) | les règles automatiques (ADR-0034) sont rendues dans les mêmes collections que les règles de l'utilisateur, avec `read_only: true`, `managed_by` et une **catégorie** ; filtre et tri par type et par catégorie sur toutes les règles (`?category=`, `?sort=`) | DÉCIDÉ (principe), forme PROPOSÉ |

Opérations groupées dans l'interface web : confirmation par case à cocher, si l'utilisateur en a les droits ; suppression unitaire : saisie du nom (ADR-0039). Côté API, rien ne change : `CloisonOS-API-Force-Delete` et `CloisonOS-API-Force-Create` (A32.13).

## 8 ter. Contrat de J4 : adresses, tunnels, nomades, Perimeters (2026-12-31)
Contrat sur lequel s'appuie le développement de J4. **Livrées** : adresses des interfaces (§ 8 ter.2) et Perimeters (§ 8 ter.5, sans effet tant qu'aucun tunnel n'existe). Les autres routes ne le sont pas encore. DÉCIDÉ (porteur, A50 à A55) : ce que fixent les ADR cités. PROPOSÉ : la forme des champs et les codes nouveaux, sauf mention contraire. Une fois une route codée, son schéma dans la spécification OpenAPI fait foi (§ 5).

### 8 ter.1 Règles communes
1. **Méthodes** (§ 3) : `POST` rend `201`, `Location`, `ETag` et l'objet ; `PUT` et `PATCH` rendent `200`, `ETag` et l'objet ; `DELETE` rend `204`. `If-Match` obligatoire sur `PUT`, `PATCH` et `DELETE` : `428` absent, `412` périmé.
2. **`?dry_run=true`** sur toute écriture : mêmes contrôles, mêmes erreurs, rien d'écrit. Un `POST` ou un `DELETE` à blanc rend `200`.
3. **Corps** : `POST` `{name, id?, spec}` ; `PUT` `{name, spec}` avec tous les champs obligatoires (`{spec}` pour une interface, dont le nom est fixe) ; `PATCH` `{name?, spec?}`, un champ absent garde sa valeur, un tableau est remplacé en entier. `null` est refusé (ADR-0041) ; une chaîne ou un tableau vide efface un champ facultatif.
4. **Références** entre objets (`tunnel`, `interface`) : nom ou UUID, et identifiant pour un tunnel (§ 1). L'API enregistre l'UUID : un renommage ne casse rien. Elle rend le nom.
5. **Application** : l'API enregistre, puis un composant privilégié contrôle de nouveau et applique. `status.application` : `state` (`applied`, `pending`, `failed`) et `detail`. Un échec n'annule pas l'enregistrement, il est rejoué.
6. **Statut d'un refus** : `400` quand le corps est fautif à lui seul ; `409` quand il se heurte à un autre objet. Exception : un recouvrement entre interfaces rend `400 invalid_field` (§ 8 ter.2).
7. **Enclaves** : `mgmt` et `system` n'ont ni tunnel ni Perimeter autre que `default` ; `POST` y rend `403 read_only`. Partout, `default` est en lecture seule dans le MVP (DÉCIDÉ, A54).

**Codes nouveaux**

| `code` | Statut | Sens | Informations renvoyées |
|---|---|---|---|
| `confirmation_refused` | 409 | rien à confirmer, délai passé, ou connexion qui n'arrive pas par la nouvelle adresse | `detail` |
| `already_exists` | 409 | nom ou identifiant déjà pris dans l'Enclave | `errors[].pointer` |
| `conflict` | 409 | recouvrement ou incompatibilité avec un autre objet | `errors[].pointer` ; `errors[].detail` nomme l'autre objet |
| `tunnels_indistinguishable` | 409 | deux tunnels nomades que rien ne départage (§ 8 ter.4) | `errors[].pointer` ; nom de l'autre tunnel |
| `tunnel_in_use` | 409 | suppression d'un tunnel cité par un Perimeter | noms des Perimeters |
| `issuer_in_use` | 409 | suppression d'une autorité employée par un tunnel | noms des tunnels |
| `external_issuer` | 409 | émission demandée pour une population dont l'autorité est externe | `detail` |
| `address_in_use` | 409 | adresse retirée d'une interface alors qu'un tunnel l'emploie | `errors[].pointer` ; nom du tunnel |
| `no_interface` | 409 | l'Enclave n'a aucune interface à elle | `detail` |
| `limit_exceeded` | 409 | plafond d'objets ou de règles atteint | `detail` : plafond et valeur demandée |

### 8 ter.2 Adresses des interfaces
DÉCIDÉ ([ADR-0025](../decisions/ADR-0025-bootstrap-default-enclaves.md), révision du 2026-12-31, A53), sauf `address_in_use`, dont seul le statut `409` est arbitré. Mêmes routes que les cases des classes d'adresses.

| Méthode et chemin | Corps | Réponse |
|---|---|---|
| `PATCH /interfaces/{interface}` | `{spec}` : champs à modifier, un au moins ; ou `{"confirm": true}`, seul | `200` |
| `PUT /interfaces/{interface}` | `{spec}` en entier : les cinq cases, `ipv4`, `ipv6` | `200` |

`spec` garde ses cinq cases et gagne :

```json
"ipv4": { "dhcp": false, "addresses": ["10.0.3.77/24", "10.0.3.78/24"], "gateway": "10.0.3.2" },
"ipv6": { "addresses": ["fd12:3456::77/64"], "gateway": "fd12:3456::1" }
```

| Champ | Contraintes |
|---|---|
| `ipv4.dhcp` | booléen ; avec `addresses`, le bail et les adresses statiques s'ajoutent. Obligatoire en `PUT` |
| `ipv4.addresses`, `ipv6.addresses` | 16 au plus par famille, notation CIDR canonique ; la première est l'adresse principale, les suivantes des alias. Sur `edge`, le trafic de la plateforme (DNS, NTP) sort par la première ; avec un bail DHCP, par celle du bail (DÉCIDÉ, I9). Obligatoires en `PUT`, vides admises |
| `ipv4.gateway`, `ipv6.gateway` | facultative, dans un réseau statique de l'interface ; lien local admis en IPv6, sans zone. `""` l'efface. Absente avec DHCP : celle du bail |

`ipv4` et `ipv6` sont absents d'une réponse si l'adressage n'est pas connu.

**`status.addressing`** : dernier changement.

| `state` | Sens |
|---|---|
| `pending` | enregistré, appliqué en quelques secondes, dans la minute au plus tard |
| `applied` | en vigueur |
| `unconfirmed` | interface de `mgmt`, en vigueur à l'essai jusqu'à `deadline` |
| `reverted` | rejeté ou annulé, cause dans `detail` ; `spec` rend l'adressage en vigueur |

`status.addresses` reste le constat, adresse du bail comprise. `status.warnings` gagne `networks_overlap` : même réseau que sur une interface d'une autre Enclave.

**Interface de `mgmt`** : après application, l'API redémarre avec un certificat à ses nouvelles adresses. La confirmation n'est reçue que d'une connexion ouverte ensuite, vers une adresse que porte l'interface. Sans elle, retour à l'adressage précédent 5 min après l'application, à une minute près. Un redémarrage rejette aussi un changement non confirmé. Revenir soi-même à l'adressage confirmé s'applique sans essai.

| Statut, `code` | Cas |
|---|---|
| `400 invalid_field` | adresse refusée, avec son rang (`#/spec/ipv4/addresses/0`) : forme non canonique ; adresse réservée, de bouclage, de lien local, multicast, de réseau ou de diffusion ; réseau de la sonde ou d'un lien entre Enclaves ; adresse déjà portée ; réseau qui en recouvre un autre dans la même portée ; deuxième passerelle d'une famille dans la même portée ; sur `mgmt`, adresse hors des plages d'administration (ADR-0032) ou plus aucune adresse |
| `403 read_only` | lien entre Enclaves |
| `409 confirmation_refused` | voir § 8 ter.1 |
| `409 address_in_use` | avec les tunnels : l'adresse est employée par un tunnel |
| `409 conflict` | l'adressage demandé casserait un Perimeter : le changer d'abord (A60) |
| `412`, `428` | `If-Match` périmé, absent |
| `503 config_unavailable` | rien de publié depuis le démarrage, ou enregistrement en échec |

**Portée** des contrôles entre interfaces : la table de routage (DÉCIDÉ, A54, [ADR-0005](../decisions/ADR-0005-perimeter.md)). Dans `edge`, une interface à adresse statique et sans passerelle a la sienne (`status.fib`). Deux de ces interfaces peuvent porter la même plage, et la même adresse. Un recouvrement est refusé dans la table de l'Enclave, et entre elle et la table d'une interface (A60).

**En lecture seule** : `status.fib` (entier) et `status.perimeters` (noms des Perimeters qui exposent l'interface).

### 8 ter.3 Tunnels
Collection `/enclaves/{enclave}/tunnels`, routes du § 8. Déclaration d'un tunnel de sites :

```json
{
  "name": "lyon",
  "spec": {
    "description": "Agence de Lyon",
    "role": "site-to-site",
    "transport": "udp",
    "local": { "interface": "vtnet0", "addresses": ["198.51.100.20"] },
    "remote": ["192.0.2.10"],
    "authentication": { "method": "psk", "psk": { "generate": true }, "remote_id": "192.0.2.10" }
  }
}
```

| Champ de `spec` | Sites | Nomades | Contraintes |
|---|---|---|---|
| `description` | facultatif | facultatif | 255 octets au plus |
| `role` | `site-to-site` | `nomad` | fixé à la création |
| `transport` | obligatoire | obligatoire | `udp` ou `tcp`, sans repli (ADR-0019) |
| `local.interface` | obligatoire | obligatoire | interface de la même Enclave ; jamais un lien entre Enclaves (DÉCIDÉ, ADR-0006) |
| `local.addresses` | facultatif | facultatif | une par famille au plus, portée par l'interface ; obligatoire si elle en porte plusieurs de cette famille |
| `remote` | obligatoire | obligatoire | 1 à 16 adresses, préfixes ou noms DNS ; `["*"]` pour un nomade seulement (ADR-0034) |
| `port_forward` | facultatif | facultatif | port TCP, 0 par défaut ; `tcp` seulement |
| `authentication` | obligatoire | obligatoire | ci-dessous |
| `ike_suite` | facultatif | refusé | `aes256gcm16-prfsha384-ecp384` (S1, défaut) ou `aes256-sha384-ecp384` (S2) |
| `pool`, `dns`, `limits` | refusés | § 8 ter.4 | |

`remote_prefixes`, `exposures` et sélecteurs de trafic n'existent pas ici : ils sont au Perimeter (DÉCIDÉ, ADR-0005).

**Suites et durées** (DÉCIDÉ, A54, [ADR-0009](../decisions/ADR-0009-crypto-policy.md) ; nom du champ PROPOSÉ)

| | IKE | ESP | Emploi |
|---|---|---|---|
| **S1** | `aes256gcm16-prfsha384-ecp384` | `aes256gcm16-ecp384` | par défaut, sites et nomades |
| **S2** | `aes256-sha384-ecp384` | celle de S1 | tunnel de sites, sur choix explicite |

Une seule suite est proposée au pair : S2 remplace S1, elle ne s'y ajoute pas. Durées : IKE 2 h 30, ESP 50 min, sans champ. **À vérifier avant de les figer dans le code** : conformité point par point aux guides de l'ANSSI, tunnels réels avec les clouds.

**`authentication` d'un tunnel de sites**

| Champ | Contraintes |
|---|---|
| `method` | `certificate` (défaut) ou `psk` |
| `local_id`, `remote_id` | identités IKE, 255 octets au plus ; par défaut les adresses. Avec `certificate`, `remote_id` est obligatoire (DÉCIDÉ, A54) |
| `ca` | avec `certificate`, obligatoire (DÉCIDÉ, A54) : certificats de l'autorité du pair, sans leur clé privée, en chaîne PEM de 16 Kio au plus. Une clé privée est refusée, sans être journalisée |
| `psk` | avec `psk`, **en écriture seule** : `{"generate": true}`, ou `{"value": "…", "encoding": "ascii", "ignore_strength_check": false}` ; `encoding` : `ascii` (défaut), `hex`, `base64` |

- **Clé générée** (48 caractères, ADR-0026) : rendue **une seule fois**, dans `generated_psk`, à la racine de la réponse qui la crée. Une lecture ne rend que `{"set": true}`.
- **Remplacer la clé** : `PATCH` avec un nouvel objet `psk`. `PUT` sans `psk` garde la clé en place, pour qu'un automate n'ait pas à la connaître.
- `ignore_strength_check: true` reste visible en lecture et à l'audit.

**`status`** : `application` ; `state` (`up`, `down`, `connecting`, `blocked` : contrôle préalable en échec, cause dans `detail`) ; `perimeters` (noms) ; `peers` (résolution DNS, comme dans `automatic`) ; `paths`, liste générée (DÉCIDÉ, ADR-0043), un seul élément en J4 :

```json
"paths": [{
  "id": 1, "local": "198.51.100.20", "remote": "192.0.2.10", "interface": "ipsec1",
  "ike": { "state": "established", "since": "2026-12-31T09:00:00Z" },
  "child": { "state": "installed", "since": "2026-12-31T09:00:00Z", "bytes_in": 18230, "bytes_out": 9120 }
}]
```

`ike.proposal` et `child.proposal` rendent la suite négociée.

| Statut, `code` | Cas |
|---|---|
| `400 invalid_field` | valeur refusée ; champ d'un autre rôle ; `psk` pour un nomade ou avec `remote` à `*` (DÉCIDÉ, ADR-0019) ; `["*"]` pour un tunnel de sites ; `local` sur un lien entre Enclaves ; `role` modifié ; clé trop faible |
| `409 already_exists` | nom ou identifiant pris |
| `409 conflict` | même adresse locale, même pair et même `remote_id` qu'un autre tunnel ; `port_forward` déjà pris |
| `409 no_interface` | `edge` sans interface |
| `409 limit_exceeded` | plafond des ancres (ADR-0034) |
| `409 tunnel_in_use` | `DELETE` d'un tunnel cité par un Perimeter |

`DELETE` coupe le tunnel, puis retire ses règles. Une modification qui touche le chiffrement ou les adresses rouvre le tunnel ; `name` et `description` ne coupent rien.

### 8 ter.4 Tunnels nomades et leurs clients
Même collection. Dans `nomad` (recommandée) ou dans `edge` : l'Enclave est dans le chemin, le corps est le même (DÉCIDÉ, ADR-0044).

```json
{
  "name": "nomades-support",
  "spec": {
    "role": "nomad",
    "transport": "udp",
    "local": { "interface": "vtnet3" },
    "remote": ["*"],
    "authentication": { "method": "certificate", "issuer": "nomades-support" },
    "pool": ["10.250.0.0/24", "fd00:250::/64"],
    "dns": ["172.16.50.53"]
  }
}
```

| Champ | Contraintes |
|---|---|
| `authentication.method` | `certificate` seulement (DÉCIDÉ) |
| `authentication.issuer` | autorité qui définit la population (DÉCIDÉ, ADR-0019), par nom, UUID ou identifiant. Absente au `POST` : une autorité interne est créée avec le tunnel, du même nom (DÉCIDÉ) ; absente d'un `PUT` : inchangée. Inconnue : `400 invalid_field` |
| `authentication.policy` | facultatif : OID de politique exigé du certificat |
| `authentication.san`, `authentication.subject` | facultatifs, l'un ou l'autre : motif de SAN ou de DN, 255 octets au plus ; `*` vaut une valeur entière ou le début d'un SAN (`*@exemple.fr`) |
| `pool` | obligatoire : un préfixe IPv4, un préfixe IPv6 ou les deux ; ne recouvre ni un réseau de l'Enclave, ni un autre pool, ni une identité BINAT, ni un `remote_prefixes` |
| `dns` | facultatif, 4 adresses au plus |
| `limits` | facultatif, mode ANY (ADR-0034) : `max_src_states`, `max_src_conn`, `max_src_conn_rate` (par minute), `max_pkt_rate` (par seconde) |

- **Aucun format d'identité n'est exigé** (DÉCIDÉ) : sans critère, tout certificat valide et non révoqué de `issuer` est admis.
- **Tunnels indiscernables refusés** (DÉCIDÉ) : deux tunnels nomades de même adresse locale et de même port doivent avoir des autorités qui ne se recouvrent pas. Deux autorités externes se recouvrent si une même autorité signe les postes des deux, ou si une autorité qui signe pour l'une est placée sous une autorité qui signe pour l'autre, racine comprise. Partager un intermédiaire de liaison n'est pas un recouvrement. À autorités égales ou qui se recouvrent, les tunnels doivent porter le même critère, avec des valeurs qu'aucun certificat ne peut remplir toutes les deux ; dans le doute, `409 tunnels_indistinguishable`.
- **Réseaux poussés au poste** : déduits des `exposures` du Perimeter, plus la sonde. Pas de champ.
- `status.paths` : `state` vaut `listening`, avec `sessions` (nombre de postes connectés).

**Clients** : `/enclaves/{enclave}/tunnels/{tunnel}/clients`.

| Méthode et chemin | Corps | Réponse |
|---|---|---|
| `GET …/clients`, `GET …/clients/{client}` | | `200` |
| `POST …/clients` (autorité interne) | `{name, csr}` : CSR PEM, ECDSA P-384, 4 Kio au plus ; sujet et noms demandés ignorés (ADR-0026) | `201`, avec `certificate` : chaîne PEM, rendue aussi en lecture |
| `DELETE …/clients/{client}` | `{reason?}`, 255 caractères au plus | `204` : certificat révoqué, session en cours coupée |
| `GET …/clients/{client}/profile` | | `200` : profil sans secret (cloisonos#41) |

```json
{
  "id": 7, "uuid": "019b7000-0000-7000-8000-000000000007", "name": "poste-042",
  "status": {
    "certificate": {
      "issuer": "CN=nomades-support,OU=4f2a91,O=CloisonOS", "serial": "5d0c7e91a3",
      "not_before": "2026-12-31T09:00:00Z", "not_after": "2027-12-31T09:00:00Z"
    },
    "session": { "since": "2026-12-31T09:12:00Z", "remote": "192.0.2.77", "addresses": ["10.250.0.5", "fd00:250::5"] }
  },
  "meta": { "version": 1, "created_at": "2026-12-31T09:00:00Z", "updated_at": "2026-12-31T09:00:00Z" }
}
```

**Émetteur et numéro de série** désignent le poste dans l'audit et la révocation (DÉCIDÉ) ; `name` est un libellé. `serial` : hexadécimal, minuscules. `session` : absent si le poste n'est pas connecté. Erreurs propres : `400 invalid_field` (CSR refusée), `409 already_exists` ; `/clients` d'un tunnel de sites : `404`.

**Avec une autorité externe** (DÉCIDÉ) : `POST …/clients` rend `409 external_issuer` ; la liste montre les postes déjà vus, ajoutés à leur première connexion, sans `name` ; `DELETE …/clients/{client}` bloque le poste (ci-dessous) ; `…/profile` ne change pas.

#### Autorités des nomades
Une autorité par population (DÉCIDÉ, A55, [ADR-0026](../decisions/ADR-0026-secret-generation-mini-pki.md)). Vocabulaire : une **autorité émettrice** (Tier 3) est l'intermédiaire de la mini-PKI, placé sous l'intermédiaire « identités », qui signe les certificats des postes d'une population.

- **`internal`** (défaut) : autorité émettrice de l'appliance, clé dans `cloison-secretd`, jamais rendue.
- **`external`**, au choix du client : **la PKI interne de l'entreprise** (AD CS, par exemple), pleinement admise. L'administrateur charge les certificats de sa racine et, s'il y en a, de ses intermédiaires. Ces autorités n'ont pas à être reconnues par les navigateurs. Les postes gardent les certificats que leur DSI leur fournit.

**Seule la clé privée d'une autorité est refusée.** L'appliance vérifie les certificats des postes, elle n'en signe pas au nom du client : elle n'a pas besoin de cette clé.

```json
{
  "name": "partenaire",
  "type": "external",
  "root_ca": { "certificate": "-----BEGIN CERTIFICATE-----\n…" },
  "intermediate_cas": [
    { "certificate": "-----BEGIN CERTIFICATE-----\n…", "signs_clients": false },
    { "certificate": "-----BEGIN CERTIFICATE-----\n…", "signs_clients": true }
  ]
}
```

Par exception au § 8 ter.1, les champs sont à la racine du corps, sans `spec`. La lecture ajoute `id`, `uuid`, `status` et `meta`.

| Champ | Contraintes (DÉCIDÉ, sauf mention) |
|---|---|
| `type` | `internal` (défaut) ou `external` ; fixé à la création |
| `root_ca` | une seule racine, obligatoire avec `external`, refusé avec `internal` |
| `intermediate_cas` | obligatoire avec `external`, de 0 à 3 objets, `[]` admis ; refusé avec `internal` |
| `signs_clients` | booléen : cette autorité signe directement des certificats de postes (tableau ci-dessous) |
| `certificate` | un seul certificat PEM (sans sa clé privée), 8 Kio au plus (taille PROPOSÉ). Une clé privée jointe fait refuser la demande ; elle n'est ni journalisée, ni rendue dans l'erreur |

Routes (PROPOSÉ) :

| Méthode et chemin | Rôle |
|---|---|
| `GET`, `POST /pki/issuers` | liste, création |
| `GET /pki/issuers/{issuer}` | détail ; `status` : par certificat, sujet, empreinte SHA-256 et échéance ; `tunnels` ; `warnings` |
| `PUT /pki/issuers/{issuer}` | remplacement des certificats d'une autorité externe ; pour une interne, nom seulement |
| `DELETE /pki/issuers/{issuer}` | `409 issuer_in_use` si un tunnel l'emploie. Supprimer un tunnel ne supprime pas son autorité |
| `GET /pki/issuers/{issuer}/crl` | interne : liste signée par l'appliance, lisible sans session et cachable. Externe : dernières listes chargées, avec session |
| `PUT /pki/issuers/{issuer}/crl` | externe seulement : `{"crls": ["<PEM>"]}`, une par autorité de la chaîne, signature contrôlée. Interne : `403 read_only` |
| `GET`, `POST /pki/issuers/{issuer}/revocations`, `DELETE …/{revocation}` | externe seulement : blocage local d'un certificat, `{issuer, serial, reason?}`, `issuer` étant le DN rendu par `/clients` ; levée du blocage |

**Qui signe les postes d'une autorité externe** (DÉCIDÉ)

| `intermediate_cas` | Racine | Intermédiaires |
|---|---|---|
| `[]` | signe les postes | sans objet |
| un seul | ne signe pas | signe ; `signs_clients` peut être omis, `false` est refusé |
| deux ou trois | ne signe pas | `signs_clients` obligatoire sur chacun, au moins un à `true` |

- Un poste n'est admis que si une autorité à `signs_clients: true` a signé **directement** son certificat. Plusieurs peuvent l'être, par exemple pendant une migration de PKI.
- `signs_clients: false` : l'intermédiaire relie seulement un autre à la racine. Passer une autorité de `true` à `false` refuse ses postes et coupe leurs sessions.
- Le champ est obligatoire dès deux intermédiaires : sinon, en ajouter un second retirerait sans avertissement au premier sa valeur automatique.
- La lecture rend toujours la valeur appliquée, racine comprise. Sur la racine, elle se déduit du tableau : une valeur différente envoyée en écriture est refusée. Dans l'interface web : une case à cocher par intermédiaire.
- La racine ne doit jamais être celle d'une autorité reconnue par les navigateurs.
- **Migration qui change aussi la racine** : certificat croisé (la nouvelle racine signée par l'ancienne, chargée comme intermédiaire), ou seconde autorité avec son propre tunnel nomade.
- Mise en œuvre : la connexion strongSwan ne cite que les autorités à `signs_clients: true` ; la racine est chargée à part, comme ancre, et les intermédiaires de liaison sans être cités. Chaque connexion cite toujours ses autorités : une racine externe ne vaut que pour les tunnels qui l'emploient.
- **Contrôle à ajouter** : strongSwan 6.2.0 se contente d'une autorité concordante **quelque part** dans la chaîne (lu dans `auth_cfg.c`). CloisonOS doit donc contrôler l'émetteur direct avant d'ouvrir le trafic du poste ; mécanisme à choisir et à essayer.

**Contrôles au chargement** (DÉCIDÉ), `400 invalid_field` avec le rang (`#/intermediate_cas/0/certificate`)
- racine autosignée ; `CA:TRUE` et `keyCertSign` partout ;
- chaque intermédiaire remonte à la racine, directement ou par un autre du tableau ;
- certificats en cours de validité, sans doublon ; algorithmes de l'[ADR-0009](../decisions/ADR-0009-crypto-policy.md) (ECDSA P-256 ou P-384, ou RSA de 3072 bits au moins ; signatures SHA-256 au moins. À vérifier avec les guides de l'ANSSI avant de figer la liste dans le code).

Une autorité de l'appliance chargée comme externe : `409 conflict`. Un `PUT` rejoue les contrôles des tunnels qui l'emploient (`409 tunnels_indistinguishable`) et coupe les sessions qui ne sont plus admises. Les échéances sont visibles et donnent une alerte.

**Révocation avec une autorité externe** (DÉCIDÉ) : l'appliance ne peut pas signer la liste de cette autorité. Deux moyens, qui s'ajoutent : le blocage local, par émetteur et numéro de série, immédiat ; la liste du client, chargée par l'API.
- Chaque autorité a sa propre liste ; aucun téléchargement automatique dans le MVP. Un poste révoqué par la DSI reste donc admis tant que la nouvelle liste n'est pas chargée ou que le poste n'est pas bloqué localement.
- Liste périmée : la dernière est gardée, avec une alerte, sans couper personne ; refus strict en option (nom du champ PROPOSÉ).
- Taille admise pour cette route : OUVERT (B35), une grande liste dépassant les 64 Kio d'un objet (A32.20).

**Certificat de la passerelle** (DÉCIDÉ) : toujours émis par la mini-PKI. Les postes du client doivent donc faire confiance à la racine de l'appliance, que porte le profil. Un certificat de passerelle signé par une PKI externe est hors MVP.

### 8 ter.5 Perimeters
Modèle DÉCIDÉ ([ADR-0005](../decisions/ADR-0005-perimeter.md) et [ADR-0006](../decisions/ADR-0006-ipsec-attachment-model.md), révisions du 2026-12-31, A52).

| Méthode et chemin, sous `/enclaves/{enclave}` | Rôle |
|---|---|
| `GET`, `POST /perimeters` | liste, `default` (id 0) compris ; création |
| `GET`, `PUT`, `PATCH`, `DELETE /perimeters/{perimeter}` | lecture, remplacement, modification, suppression |
| `GET /perimeters/{perimeter}/automatic` | règles, routes et FIB générées, en lecture seule |

Les bindings n'ont pas de route : le Perimeter se change d'un bloc, sans état intermédiaire.

```json
{
  "id": 1,
  "uuid": "019b7000-0000-7000-8000-000000000001",
  "name": "agences",
  "spec": {
    "description": "Agences de Lyon et de Paris",
    "bindings": [
      { "tunnel": "lyon", "mode": "shared", "remote_prefixes": ["10.1.0.0/16", "fd00:1::/64"] },
      { "tunnel": "paris", "mode": "shared", "remote_prefixes": ["10.2.0.0/16", "fd00:2::/64"] }
    ],
    "exposures": [
      { "interface": "vtnet2", "local": "172.16.50.0/24", "binat": "10.184.201.0/24" },
      { "interface": "vtnet2", "local": "fd00:50::/64" }
    ],
    "policies": [
      { "from": "remote", "to": "exposures", "services": [{ "protocol": "tcp", "ports": ["443", "8000-8010"] }, { "protocol": "icmp" }] },
      { "from": "exposures", "to": "remote", "services": [{ "protocol": "any" }] }
    ]
  },
  "status": { "read_only": false, "application": { "state": "applied" }, "refused_packets": 38 },
  "meta": { "version": 3, "created_at": "2026-12-31T09:00:00Z", "updated_at": "2026-12-31T09:05:00Z" }
}
```

`spec`, en JSON Schema :

```json
{
  "type": "object", "additionalProperties": false,
  "required": ["bindings", "exposures", "policies"],
  "properties": {
    "description": { "type": "string", "maxLength": 255 },
    "bindings": { "type": "array", "minItems": 1, "maxItems": 8, "items": {
      "type": "object", "additionalProperties": false, "required": ["tunnel"],
      "properties": {
        "tunnel": { "type": "string", "maxLength": 36 },
        "mode": { "enum": ["shared"], "default": "shared" },
        "remote_prefixes": { "type": "array", "minItems": 1, "maxItems": 32, "uniqueItems": true,
          "items": { "type": "string", "maxLength": 43 } } } } },
    "exposures": { "type": "array", "minItems": 1, "maxItems": 32, "items": {
      "type": "object", "additionalProperties": false, "required": ["interface", "local"],
      "properties": {
        "interface": { "type": "string", "maxLength": 36 },
        "local": { "type": "string", "maxLength": 43 },
        "binat": { "type": "string", "maxLength": 43 } } } },
    "policies": { "type": "array", "maxItems": 16, "items": {
      "type": "object", "additionalProperties": false, "required": ["from", "to", "services"],
      "properties": {
        "from": { "enum": ["remote", "exposures"] },
        "to": { "enum": ["remote", "exposures"] },
        "services": { "type": "array", "minItems": 1, "maxItems": 16, "items": {
          "type": "object", "additionalProperties": false, "required": ["protocol"],
          "properties": {
            "protocol": { "enum": ["tcp", "udp", "icmp", "any"] },
            "ports": { "type": "array", "minItems": 1, "maxItems": 16,
              "items": { "type": "string", "pattern": "^[0-9]{1,5}(-[0-9]{1,5})?$" } } } } } } } }
  }
}
```

- **`remote_prefixes`** : obligatoire pour un tunnel de sites, refusé pour un tunnel nomade, dont le pool en tient lieu.
- **`binat`** : identité vue par le pair, un pour un, de même taille et de même famille que `local`. Absent : l'identité est `local`.
- **`policies`** : une règle autorise, jamais ne refuse ; liste vide, rien ne passe. `from` et `to` diffèrent. `remote` désigne toutes les sources de tous les bindings.
- **Services** : `icmp` vaut la demande d'écho, IPv4 et IPv6 ; `ports` pour `tcp` et `udp` seulement, absent : tous.
- **Application** (A60) : en quelques secondes, dans la minute au plus tard, suppression comprise ; `status.application` dit `pending`, `applied` ou `failed`, avec la cause. Un Perimeter qui cite un tunnel nomade reste `failed` jusqu'au lot des nomades.
- **Plafonds** (PROPOSÉ) : 32 Perimeters par Enclave, 2 000 règles générées par Perimeter ; au-delà, `409 limit_exceeded`.

**Refus**

| Cas | Réponse |
|---|---|
| préfixe non canonique, `/0`, ou qui touche une plage réservée, la sonde ou un lien entre Enclaves | `400 invalid_field` |
| `binat` de taille ou de famille différente ; `from` égal à `to` ; `ports` hors `tcp` et `udp` | `400 invalid_field` |
| même réseau distant, ou réseaux qui se recouvrent, dans deux bindings du Perimeter | `400 invalid_field` |
| tunnel nomade avec un autre binding ; `remote_prefixes` absent, ou présent à tort | `400 invalid_field` |
| tunnel ou interface inconnus dans l'Enclave ; interface qui est un lien entre Enclaves | `400 invalid_field` |
| `local` hors des réseaux de l'interface citée ; interface en DHCP, ou qui porte une passerelle ou l'adresse locale d'un tunnel | `409 conflict` |
| réseau distant qui en recouvre un autre, entre Perimeters qui citent la même interface ou le même tunnel | `409 conflict` |
| même couple (réseau distant, identité vue par le pair) qu'un autre Perimeter, recouvrement compris | `409 conflict` |
| réseau distant qui recouvre un réseau local ou une identité du même LAN | `409 conflict` |
| tunnel nomade déjà cité par un autre Perimeter | `409 conflict` |
| écriture sur `default` ; `POST` dans `mgmt` ou `system` | `403 read_only` |

Exemple :

```json
{
  "type": "https://cloison-os.fr/api/problemes/conflict", "title": "Conflict", "status": 409, "code": "conflict",
  "detail": "Deux Perimeters du même LAN ont des réseaux distants qui se recouvrent.",
  "errors": [{ "pointer": "#/spec/bindings/0/remote_prefixes/0", "detail": "recouvre un réseau du Perimeter partenaire, sur la même interface" }]
}
```

**Admis** : un même LAN pour plusieurs populations ; plusieurs populations par un même tunnel, si leurs réseaux distants sont disjoints ; une même plage locale sur deux LAN, si les identités diffèrent ; un même réseau distant vers deux LAN, si les identités diffèrent.

**Effets** (DÉCIDÉ, ADR-0005) : une modification qui touche le trafic coupe les connexions du Perimeter, pas celles des autres. La suppression coupe ses connexions et laisse ses tunnels montés ; `DELETE ?dry_run=true` rend `{bindings, interfaces, connections}`, et l'interface web fait saisir le nom.

**Suite, par ajout seulement** : `mode: dedicated`, `priority`, filtres BGP sur le binding, règles plus fines.

### 8 ter.6 Enclave `nomad`
`GET /enclaves` la rend si elle a été déclarée à l'initialisation ; sinon `404` sur son nom. Aucune route ne la crée ni ne la supprime dans le MVP (DÉCIDÉ, ADR-0025).

### 8 ter.7 `cloison:` et CLI
Mêmes champs, mêmes contrôles (ADR-0038). Dans `cloison:`, une interface peut se désigner par un sélecteur, puisque son nom peut être inconnu. Jamais de clé partagée : une clé demandée est générée, puis se remplace par l'API.

```yaml
cloison:
  enclaves:
    - name: edge
      interfaces: [{ byOrder: 0 }, { byOrder: 2 }]
      tunnels:
        - name: lyon
          role: site-to-site
          transport: udp
          local: { interface: { byOrder: 0 } }
          remote: [192.0.2.10]
          authentication: { method: psk }
      perimeters:
        - name: agences
          bindings: [{ tunnel: lyon, remote_prefixes: [10.1.0.0/16] }]
          exposures: [{ interface: { byOrder: 2 }, local: 172.16.50.0/24 }]
          policies:
            - { from: remote, to: exposures, services: [{ protocol: tcp, ports: ["443"] }] }
    - name: nomad                 # facultative
      interfaces: [{ byOrder: 3 }, { byOrder: 4 }]
```

```text
cloison interface set vtnet1 ipv4=10.0.3.77/24 gateway4=10.0.3.2 dhcp4=false
cloison interface confirm vtnet1
cloison perimeter create agences tunnel=lyon:10.1.0.0/16,fd00:1::/64 \
        expose=vtnet2:172.16.50.0/24=10.184.201.0/24 allow=remote:tcp/443,icmp
cloison perimeter list | show | rules | set | delete
cloison issuer create partenaire type=external root-ca=@racine.pem intermediate-ca=@emettrice.pem
cloison issuer list | show | set | delete | crl | block | unblock
```

### 8 ter.8 Jeu d'attaques du banc
À ajouter à `bin/attaque-api` avec chaque lot : chaque refus des tableaux ci-dessus ; confirmation d'adressage depuis l'ancienne adresse ou après l'échéance ; clé partagée absente de toute lecture, de l'audit et des erreurs ; écritures concurrentes (`If-Match`) ; plafonds ; CSR malformée ou hors P-384 ; autorité externe : clé privée jointe (absente de l'erreur, de l'audit et des journaux), certificat sans `CA:TRUE`, chaîne rompue, doublon, plus de 3 intermédiaires, liste de révocation d'une autre autorité, `signs_clients` absent avec deux intermédiaires, ou à `false` partout ; certificat valide sous la racine mais signé par une autre autorité que celles à `signs_clients: true`, y compris par une autorité placée sous l'une d'elles.

## 9. Après le MVP
Perimeters et bindings au-delà de leur version minimale (ADR-0005, ADR-0006 ; version minimale : § 8 ter.5), BGP (ADR-0007, juste après le MVP), profils de pairs (ADR-0008), Enclaves supplémentaires, comptes et rôles, politiques d'accès (ADR-0028), versions de configuration et export Git signé, déverrouillage en mode dégradé (ADR-0015), réinitialisation depuis la console (ADR-0014), GéoIP et réputation (ADR-0035), certificats publics ACME, tâches asynchrones (`202`, `/api/v0/jobs/{id}`), RBAC par Enclave.

## 10. Correspondance avec les clients
Chaque route du référentiel a sa ligne ici (règle de travail ci-dessus, point 2 et 3) ; une case vide se lit « non évalué », un tiret « non concerné ».
| Ressource | CLI | Web | `cloison-init` (`cloison:`) | Terraform/OpenTofu | Ansible |
|---|---|---|---|---|---|
| session | `login`, `logout`, `whoami` | connexion | — | session de la CLI, ou mTLS | session de la CLI, ou mTLS |
| session : transport `cookie`, `CloisonOS-API-CSRF-Token` (§ 6.1, A33) | aucun impact : `bearer` reste le défaut, la CLI n'envoie ni champ ni en-tête de plus, et `Authorization` l'emporte sur le cookie | connexion, déconnexion, rechargement (`whoami` rend `csrf_token`) ; seul client de ce transport | non concerné : socket local | non concerné : authentification mTLS, sans session | non concerné : authentification mTLS, sans session |
| révision A32 : préfixe `/api/v0/`, erreurs RFC 9457, tailles, désignation (cloisonos#46) | adaptée (`internal/apiclient` : chemins de `internal/apiv0`, erreurs lues par `code`, `not_initialized` distinct) ; désignation par nom et UUID court à reprendre dans les commandes à venir (`tunnel …`) | adaptée (`js/api.js` : `BASE = '/api/v0'`, lecture RFC 9457, `not_initialized`) | n'appelle pas encore l'API (déclaration en attente, aucune route de déclaration) ; noms de `cloison:` alignés sur § 1 | non concerné aujourd'hui : dépôt pas encore créé ; contrat à suivre à sa création (préfixe, `code` des erreurs, désignation par UUID) | non concerné aujourd'hui : dépôt pas encore créé ; même contrat (désignation par nom ou par UUID) |
| objets automatiques : `enclaves/automatic`, par Enclave, par tunnel (§ 7) | aucune commande encore : vue à ajouter avec `tunnel …` | aucune vue encore : règles automatiques en lecture seule dans le détail d'un tunnel (ADR-0039) | non concerné : vue en lecture seule, dérivée des tunnels | non concerné : vue dérivée de la ressource `cloisonos_tunnel`, rien à gérer | non concerné dans le MVP : lecture possible plus tard par le module `info` |
| spécification : `GET /api/v0/openapi.json` (§ 5, § 7 ; cloisonos#45) | aucune commande dans le MVP : la CLI suit les chemins d'`internal/apiv0`, compilés ; une commande de téléchargement (`cloison api spec`) pourrait venir plus tard | aucune vue tant que l'interface de documentation n'est pas arbitrée (§ 5.1) | non concerné : socket local, mêmes routes | non concerné comme ressource ; le fichier versionné du dépôt `cloisonos` est la source du schéma du provider (génération ou vérification à sa création, ticket à ouvrir avec le dépôt) | non concerné comme module ; même fichier, source de la documentation des arguments de la collection (ticket à ouvrir avec le dépôt) |
| en-têtes (§ 2 ter, A43 ; cloisonos#74) : renommage, liste blanche, `400 invalid_header` | aucun impact : la CLI n'envoie aucun en-tête `CloisonOS-*` (jeton Bearer, aucune opération groupée encore) | renommée : `js/api.js` envoie `CloisonOS-API-CSRF-Token` | non concerné : socket local, n'envoie aucun en-tête propre | nouveaux noms à employer (`CloisonOS-API-Force-*`, et `CloisonOS-API-Version` avec #72) : Cloison-OS/terraform-provider-cloisonos#1 | mêmes noms : Cloison-OS/ansible-collection-cloisonos#1 |
| corps JSON stricts (ADR-0041 ; cloisonos#66) : toute route à corps, aujourd'hui `POST /api/v0/session` | conforme : corps produits par `encoding/json` ; une saisie hors UTF-8 est refusée par la CLI, au lieu d'être altérée en silence | conforme : corps produits par `JSON.stringify` ; aucun changement | non concerné aujourd'hui : n'envoie aucun corps ; `cloison:` est analysé en YAML (ADR-0041, « Implémentation ») | n'envoyer aucun champ inconnu de la version visée, ni `null` ; longueurs en octets UTF-8 (`x-cloison-max-bytes`) : Cloison-OS/terraform-provider-cloisonos#1 | idem : Cloison-OS/ansible-collection-cloisonos#1 |
| `GET /` et fichiers de l'interface (§ 7) | aucun impact : la CLI n'appelle que les routes de l'API | l'interface elle-même ; affiche « appliance non initialisée » sur `503 not_initialized` (A37, DÉCIDÉ) | non concerné | non concerné : fichiers statiques, pas une ressource de l'API | non concerné : fichiers statiques, pas une ressource de l'API |
| status : état minimal public, détail authentifié (A38.2, § 7 ; cloisonos#57) | `status` : détail ; `-public status` : état minimal sans session | barre d'état (nom court) et page d'état (santé, détail) | non concerné : lecture seule | source de données `cloisonos_status` (détail, session ou mTLS) : Cloison-OS/terraform-provider-cloisonos#1 | module `info` (détail, session ou mTLS) : Cloison-OS/ansible-collection-cloisonos#1 |
| enclaves | `enclave list`, `enclave show` | liste | `enclaves` | source de données | module `info` |
| interfaces | `interface list`, `interface show` ; `interface set` pour les cases (J3) | vue dédiée et interfaces de chaque Enclave (ADR-0039) ; cases modifiables (J4c, cloisonos#54) | sélecteurs ; cases des classes d'adresses (J3) | source de données ; cases : à prévoir | module `info` ; cases : à prévoir |
| adresses des interfaces (J4, § 8 ter.2) | `interface set` (`ipv4=`, `gateway4=`, `dhcp4=`, `ipv6=`, `gateway6=`), `interface confirm` | formulaire, compte à rebours et confirmation : écran à définir (J4c) | adressage lu à l'initialisation seulement | à prévoir : `PUT` ; une interface de `mgmt` demande une confirmation | à prévoir, même réserve |
| alias (J3, ADR-0037) | `alias list`, `alias show`, `alias set`, `alias reset` (DÉCIDÉ le 2026-12-29) | vue à prévoir | membres des alias modifiables | à prévoir | à prévoir |
| tunnels | `tunnel …` | liste, détail, règles automatiques en lecture seule | `tunnels` | ressource `cloisonos_tunnel`, import par UUID | module `tunnel` |
| Perimeters (J4, § 8 ter.5) | `perimeter list`, `show`, `rules`, `create`, `set`, `delete` | liste, détail, création, suppression avec aperçu et saisie du nom : écrans à définir (J4c) | `perimeters` | à prévoir : ressource `cloisonos_perimeter`, import par UUID | à prévoir : module `perimeter` |
| autorités des nomades (J4, § 8 ter.4) | `issuer list`, `show`, `create`, `set`, `delete`, `crl`, `block`, `unblock` | liste, échéances, chargement des certificats d'une PKI d'entreprise, avertissements : écrans à définir (J4c) | interne : créée avec le tunnel ; externe : à prévoir, mêmes champs | à prévoir : ressource `cloisonos_pki_issuer`, import par UUID | à prévoir : module `pki_issuer` |
| clients nomades | `nomad …` | liste, émission sur CSR (autorité interne), révocation ou blocage avec motif facultatif | — | ressource `cloisonos_nomad_client` | module `nomad_client` |

Colonnes Terraform et Ansible : périmètre minimal du MVP (ADR-0038). Les états Terraform reposent sur l'UUID ; Ansible désigne par nom ou par UUID.
