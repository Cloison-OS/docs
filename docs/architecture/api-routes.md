# Référentiel des routes de l'API

Référentiel parent de toutes les intégrations ([ADR-0038](../decisions/ADR-0038-api-reference-contract-first.md)) : CLI, interface web, console, `cloison-init`, provider Terraform/OpenTofu, collection Ansible. **Toute évolution d'une intégration met d'abord ce référentiel à jour.**

**Règle de travail pour toute route ajoutée, modifiée ou retirée** (ADR-0038, révision du 2026-12-27, DÉCIDÉ) :
1. **Déclaration** dans ce référentiel, avec son statut, avant ou dans la même PR que le code.
2. **Impact sur l'interface web et la CLI** : évalué et noté dans la table de correspondance (§ 10), y compris « aucun », avec la raison.
3. **Provider Terraform/OpenTofu et collection Ansible** : prise en charge prévue si la route les concerne (ressource, source de données, module), notée au § 10 ; sinon « non concerné », avec la raison. Le travail dans leurs dépôts fait l'objet d'un ticket lié.
4. **Jeu d'attaques** : cas ajoutés au jeu du banc (`bin/attaque-api`, lab#19) pour la route (révision du 2026-12-27 d'ADR-0038).

État au 2026-12-27 : révision A32 arbitrée par le porteur ; code de `cloisonos` mis en conformité par cloisonos#46 (jalon J1 : préfixe, erreurs RFC 9457, désignation, tailles des corps). Statuts : **implémentée** (dans le code, conforme), **à adapter** (dans le code, à mettre en conformité avec la révision), **DÉCIDÉ** (arbitré, pas encore codé), **PROPOSÉ** (à réviser). Les numéros A32.n renvoient à la révision.

## 1. Désignation des objets (A32.1 à A32.5, DÉCIDÉ)
1. **Trois formes, acceptées partout** (API, CLI, web) pour désigner un objet dans son parent :
   - le **nom**, unique dans son parent et **modifiable** : renommer ne détruit jamais l'objet ; il sert aux interventions rapides (incidents, tickets) ;
   - l'**UUID v7** (RFC 9562), **invariant** : c'est la clé des états Terraform/OpenTofu et des automatismes ;
   - l'**identifiant numérique**.
2. **UUID en forme longue** (36 caractères, avec tirets) **ou courte** (32 caractères hexadécimaux) en entrée ; les réponses rendent toujours la forme longue, en minuscules.
3. **Noms** : 31 caractères au plus (un nom ne peut donc pas ressembler à un UUID court, et tient dans un nom de table pf) ; minuscules, chiffres, `-` et `_` (non réservés de la RFC 3986) ; commence par une lettre (jamais entièrement numérique). **Mots réservés**, refusés comme noms : `automatic`, `status` et les noms des sous-collections. Liste implémentée (cloisonos#46) : `automatic`, `status`, `enclaves`, `interfaces`, `tunnels`, `clients`, `perimeters`, `bindings`, `service-accounts`, `certificates` ; à compléter avec toute collection nouvelle.
4. **Identifiant numérique** : sur 16 bits (0 à 65 535) pour les objets qui portent une ancre pf (Enclaves, tunnels, Perimeters), sur 32 bits pour les autres (clients nomades, comptes de service). **Réutilisable**, et **fixé seulement à la création** : attribué par l'API, ou choisi par le client dans le `POST` ; jamais modifiable ensuite. Avant la réutilisation d'un identifiant, l'API vérifie que les ancres et les tables pf de l'objet supprimé ont disparu.
5. **Renommage** : les ancres pf reposent sur les identifiants et ne changent pas ; l'alias pf dont le nom dérive de celui de l'objet est rechargé de façon atomique, et l'audit trace l'ancien et le nouveau nom.

**Mise en œuvre** (cloisonos#46, paquet `internal/naming`, commun à l'API et à ses clients Go) :
- points 1 à 3 **implémentés** pour la désignation dans les chemins (routes `automatic`) : nom, UUID long ou court, identifiant numérique ; désignation illisible → `400 invalid_reference`, mot réservé → `400 reserved_name`, avec le paramètre fautif (`errors[].parameter`) ; objet inconnu → `404`. UUID : **majuscules admises en entrée** (RFC 9562 § 4, choix à confirmer), réponse toujours en forme longue minuscule ;
- point 4 : bornes **implémentées** dans la désignation (0 à 65 535 pour les Enclaves et les tunnels ; décimal sans zéro de tête) ; attribution, choix par le client et réutilisation : avec les routes de déclaration (§ 8) ;
- règles de nom **implémentées** à la lecture de la déclaration `cloison:` par `cloison-init` (noms d'Enclaves et de tunnels) ; à la déclaration par l'API : avec les routes de déclaration (§ 8). Le nom affiché d'un tunnel déjà appliqué qui ne suit pas ces règles ne le désigne pas ;
- point 5 : avec `PATCH` (§ 8).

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
| A32.6 | Préfixe **`/api/v0/`** ; l'interface web est servie à la racine. `v0` instable jusqu'au MVP (ADR-0038) | **implémentée** (cloisonos#46) : tout chemin sous `/api/` relève de l'API (erreurs RFC 9457, CSP fermée, `no-store`), le reste de l'interface web ; anciennes routes `/v0/…` **retirées sans alias** (choix à confirmer) |
| A32.7 | **Pas de routes courtes** (`/e/…/t/…`), ni dans l'API ni dans la CLI | DÉCIDÉ (abandonné) |
| A32.8 | Collections au pluriel, hiérarchie calquée sur le modèle objet ; appels globaux portés par la collection (`/api/v0/enclaves/automatic`). `automatic` est une vue en lecture seule, pas une collection | DÉCIDÉ |
| — | TLS 1.3 seulement, terminé par l'API dans `system` ; relais L4 dans `mgmt`, en-tête PROXY v2 (ADR-0025 § 5) | implémentée |

## 3. Méthodes (A32.9 à A32.13, DÉCIDÉ)
| Méthode | Sur | Effet |
|---|---|---|
| `GET` | collection ou objet | lecture |
| `POST` | collection | création d'un objet ; ou de **plusieurs** (corps en tableau), de façon **atomique** (tout ou rien), avec l'en-tête **`X-Force-Create: true`** et une ACL dédiée |
| `PUT` | objet | remplacement entier de l'objet, idempotent (voie de Terraform) |
| `PATCH` | objet | modification partielle (renommage, description), **JSON Merge Patch** (RFC 7396) |
| `DELETE` | objet | suppression |
| `DELETE` | collection | suppression groupée, avec l'en-tête **`X-Force-Delete: true`** et une ACL dédiée |

- **Opérations groupées** (A32.13) : en-têtes `X-Force-Create` et `X-Force-Delete`, plutôt qu'un champ dans le corps, pour que les politiques d'accès les filtrent facilement, avec une condition d'adresse source (ADR-0028). Le relais de `mgmt` travaille au niveau 4 : ce filtrage se fait **dans l'API**, par le moteur de politiques. Une validation à blanc liste ce qui serait créé ou supprimé ; chaque opération groupée émet une alerte d'audit.
- **Concurrence** (A32.18) : `ETag` sur chaque objet ; `If-Match` obligatoire pour `PUT`, `PATCH` et `DELETE` ; `412` en cas de conflit.

## 4. Principes REST (A32.14 à A32.20, DÉCIDÉ)
| # | Principe | Mise en œuvre |
|---|---|---|
| A32.14 | Sans état | Chaque requête porte son authentification. mTLS des automates : sans état. Session humaine : jeton gardé côté serveur pour la révocation (exception admise) ; sessions propres à chaque nœud d'un cluster |
| A32.15 | Mise en cache | Réponses authentifiées en `no-store` (données sensibles) ; `ETag` et `If-None-Match` → `304` pour revalider sans rien stocker chez un intermédiaire ; ressources publiques (liste de révocation) cachables avec `max-age` |
| A32.16 | Système en couches | Relais L4 et PROXY v2 ; le client ignore l'intermédiaire |
| A32.17 | Interface uniforme | Forme d'une ressource : `id`, `uuid`, `name`, `spec` (inscriptible), `status` (lecture seule), `meta` (`version`, `created_at`, `updated_at`, `managed_by`). `?dry_run=true` sur toute écriture (`plan` de Terraform, mode `check` d'Ansible). Secrets en écriture seule (la lecture rend `"set": true`). Erreurs **RFC 9457** (`application/problem+json`) avec un `code` stable et la liste des champs fautifs. Champs en `snake_case`, dates RFC 3339 UTC, durées ISO 8601 (`PT15M`), binaire en base64url ; durées en secondes **révisé le 2026-12-27** (porteur, [ADR-0041](../decisions/ADR-0041-strict-json-validation.md)) |
| A32.19 | Pagination et filtrage | `?limit=` (100 par défaut, 1 000 au plus), `?cursor=` (stable malgré les insertions), filtre par champ (`?name=`, `?role=nomad`), `?sort=` ; paramètres en anglais |
| A32.20 | Taille des corps | 4 Kio pour la session, 64 Kio pour un objet, **2 Mio** pour une opération groupée ; **plafond absolu compilé de 2 Mio** sur tout le service web, `413` au-delà (révisé le 2026-12-27, porteur). JSON strict : [ADR-0041](../decisions/ADR-0041-strict-json-validation.md). **Implémentée** (cloisonos#46) : `413 payload_too_large` ; plafond posé avant tout routage, API comme interface web, refus sur la seule longueur annoncée, sinon lecture coupée au plafond (`Content-Length` absent ou faux compris) ; session à 4 Kio à l'octet près |
| — | Décodage strict : JSON seulement (`415 unsupported_media_type` sinon), champ inconnu ou second objet refusés (`400 invalid_body`, champ fautif en `errors[].pointer`) | implémentée ; une seule fonction de décodage (`decodeBody`), point d'accroche du validateur strict d'ADR-0041 |
| A32.17 (erreurs) | Erreurs RFC 9457 : `application/problem+json`, `{type: "about:blank", title, status, detail, code, errors?}` ; `code` stable ; `errors[]` : `pointer` (champ du corps, `#/transport`) ou `parameter` (chemin ou requête), avec `detail` ; `WWW-Authenticate`, `Allow`, `Retry-After` conservés | **implémentée** (cloisonos#46), codes ci-dessous ; `type` à `about:blank` (le `code` départage) : choix à confirmer, des URI de type par code restent possibles avec la spécification OpenAPI (cloisonos#45) |
| — | En-têtes de sécurité : HSTS, `nosniff`, `no-referrer`, COOP et CORP `same-origin` ; sous l'API : CSP fermée | implémentée |
| — | Interface web : CSP sans `unsafe-inline` ni `unsafe-eval` (`default-src 'none'` ; scripts, styles, images et appels de l'origine seulement ; `form-action 'none'`, `base-uri 'none'`, `frame-ancestors 'none'`, `require-trusted-types-for 'script'`), `X-Frame-Options: DENY`, `Permissions-Policy` ; fichiers en `no-cache` avec `ETag` | DÉCIDÉ (A33, 2026-12-27, porteur ; code : cloisonos#48) |
| — | `405` avec `Allow` sur une route connue, `404` sinon | implémentée (RFC 9457, `Allow` rendu par le routeur : `GET, HEAD`, `DELETE, POST`) |

**Codes stables des erreurs** (implémentés, cloisonos#46, paquet `internal/apiv0`) :

| Statut | `code` | Cas |
|---|---|---|
| 400 | `invalid_body` | JSON illisible, vide, champ inconnu, second objet |
| 400 | `invalid_field` | valeur d'un champ refusée (`transport`) |
| 400 | `invalid_parameter` | paramètre de requête non admis |
| 400 | `invalid_reference`, `reserved_name` | désignation illisible ; mot réservé (§ 1) |
| 401 | `unauthenticated`, `invalid_token`, `authentication_failed` | aucune session ; session inconnue ou expirée ; identifiants refusés (indistinct) |
| 403 | `csrf_failed` | § 6.1 |
| 404, 405 | `not_found`, `method_not_allowed` | avec `Allow` pour le `405` |
| 413, 415 | `payload_too_large`, `unsupported_media_type` | A32.20 ; `application/json` exigé |
| 429 | `too_many_attempts` | avec `Retry-After` |
| 503 | `not_initialized`, `auth_unavailable` | appliance non initialisée (avec `Retry-After: 30`) ; `cloison-authd` indisponible |

Exemple :

```http
HTTP/1.1 503 Service Unavailable
Content-Type: application/problem+json
Retry-After: 30

{"type":"about:blank","title":"Service Unavailable","status":503,"detail":"Appliance non initialisée : le compte initial se crée sur la console.","code":"not_initialized"}
```

Réponses existantes et ADR-0041 (dates RFC 3339 UTC, durées ISO 8601, binaire en base64url, racine objet) : les réponses touchées par cloisonos#46 sont conformes ; aucune ne rend de durée ni de binaire dans son corps (`expires_at`, `time`, `resolved_at` : dates RFC 3339 UTC ; `Retry-After` reste un en-tête HTTP en secondes).
| — | Audit de chaque écriture, validations à blanc et refus compris, sans secret | DÉCIDÉ (implémentée pour les sessions) |

## 5. Documentation (A32.21, A32.22, DÉCIDÉ)
- Spécification **OpenAPI 3.1** dans le dépôt `cloisonos`, servie à `/api/v0/openapi.json` en Flex comme en Locked, après authentification ; test de conformité en CI (ADR-0038).
- Interface de documentation (Swagger UI, ou une équivalente plus légère comme Redoc ou Scalar) **servie par l'API**, à `/api/docs`, en fichiers statiques vendorisés, sans CDN, sous CSP stricte, **compilée en Flex seulement**. Caddy n'est nécessaire nulle part : le WAF repose sur HAProxy, Coraza et CrowdSec. Compatibilité de l'outil avec une CSP sans contenu en ligne : à vérifier.

## 6. Authentification (A32.23, DÉCIDÉ)
| Mode | Statut |
|---|---|
| **Session humaine** : `POST /api/v0/session` (compte local + TOTP ou code de secours), jeton `Bearer` de 15 min (60 min au plus), seule son empreinte SHA-256 est gardée ; groupe `cloison-admin` seulement, compte initial refusé (ADR-0018). Échecs indistincts, délai plancher de 1,5 s, 10 échecs par 5 min par origine et par compte, `429` avec `Retry-After` | implémentée |
| **Session de l'interface web** : même route, transport `cookie` (§ 6.1) | DÉCIDÉ (A33, 2026-12-27, porteur ; code : cloisonos#48) |
| **Automates** (Terraform, Ansible) : certificat client mTLS de 24 h au plus, émis à un compte de service par l'intermédiaire « identités » | DÉCIDÉ |
| **`cloison-init`** : par le socket local, avec une identité valable jusqu'à la fin de l'initialisation ; mêmes routes et mêmes validations que les autres clients | DÉCIDÉ |
| **RBAC par Enclave** : après le MVP ; dans le MVP, `cloison-admin` a tous les droits | DÉCIDÉ |

### 6.1 Transport de la session humaine : jeton ou cookie (DÉCIDÉ 2026-12-27, porteur, A33)
L'interface web a besoin d'une session que ses scripts ne peuvent pas lire. Elle n'a pas de route à elle (ADR-0038) : le client choisit le **transport** de la session à l'ouverture, sur la route commune.

1. **Champ `transport` de `POST /api/v0/session`** : `bearer` (défaut, comportement inchangé : la CLI n'envoie rien de plus) ou `cookie`. Toute autre valeur : `400`, sans interroger `cloison-authd`.
2. **Transport `cookie`** : la réponse ne contient **pas** le jeton de session. Il est posé dans le cookie **`__Host-cloison-session`** : `Secure`, `HttpOnly`, `SameSite=Strict`, `Path=/`, sans `Domain`, `Max-Age` égal à la durée restante de la session (15 min par défaut, 60 au plus, non renouvelable). Le corps rend `csrf_token` à la place de `token`.
3. **Jeton anti-CSRF** : dérivé du jeton de session (HMAC-SHA-256), sans rien conserver de plus côté serveur ; le connaître ne donne pas le jeton de session. `GET /api/v0/whoami` le rend aussi quand la session est portée par le cookie, pour une page rechargée ; une autre origine ne peut pas lire cette réponse (aucun en-tête CORS).
4. **Écritures authentifiées par cookie** : toute méthode qui n'est pas sûre (autre que `GET`, `HEAD`, `OPTIONS`) exige l'en-tête **`X-CSRF-Token`** ; absent ou faux : `403`, code `csrf_failed`, événement d'audit `session.csrf_refused`. Le jeton Bearer n'y est pas soumis : le navigateur ne le joint pas de lui-même.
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
| `DELETE /api/v0/session` | `/v0/session` | ferme la session | `204`. Par cookie (A33) : `X-CSRF-Token` exigé (`403` sinon), cookie effacé |
| `GET /api/v0/whoami` | `/v0/whoami` | identité de la session | `200` `{user, second_factor, recovery_codes_left?, expires_at}`  ; par cookie (A33) : `csrf_token` en plus |
| `GET /api/v0/status` | `/v0/status` | état de l'appliance ; **revu par A38.2** (ci-dessous) | `200` `{product, version, flavor, freebsd, time, time_sync, dns: {state, probe}}` |
| `GET /api/v0/enclaves/automatic` | `/v0/automatic` | tous les objets automatiques (ADR-0034) | `200` `{parents: [...]}` |
| `GET /api/v0/enclaves/{enclave}/automatic` | `/v0/enclaves/{enclave}/automatic` | ceux d'une Enclave, désignée par nom, UUID ou identifiant (§ 1) | `200`, `400` (`invalid_reference`, `reserved_name`), `404` |
| `GET /api/v0/enclaves/{enclave}/tunnels/{tunnel}/automatic` | `/v0/enclaves/{enclave}/tunnels/{tunnel}/automatic` | ceux d'un tunnel, même désignation | `200`, `400`, `404` |
| `GET /` | — (inchangé) | interface web, CSP stricte. PROPOSÉ (cloisonos#22) : fichiers embarqués dans `cloison-apid` ; `/` rend la page, les autres chemins (`/css/…`, `/js/…`, `/img/…`) sont ceux des fichiers, à l'octet près ; ni liste de répertoire ni redirection | `200`, `304` (`ETag`) ; `404` ; `405` hors `GET` et `HEAD` |

**Appliance non initialisée** (B29, cloisonos#17, DÉCIDÉ le 2026-12-27) : tant que le compte initial n'est pas créé sur la console (marqueur `/var/db/cloison-console/initialized` absent ou douteux), **toute requête**, route inconnue et `GET /` compris, reçoit `503` avec `Retry-After: 30`, avant tout traitement : `cloison-authd` n'est jamais interrogé, aucune session ne s'ouvre. L'API s'ouvre d'elle-même dès que la console pose le marqueur, sans redémarrage. Erreur RFC 9457, `code: not_initialized` (**implémentée**, cloisonos#46). Les clients (CLI, provider, collection, essai lab#10) distinguent ce `503` de celui de `POST /api/v0/session` (`cloison-authd` indisponible, `code: auth_unavailable`) par ce code. Seule exception d'ordre : un corps annoncé au-delà du plafond absolu (A32.20) reçoit `413` avant ce contrôle.

**Amendement DÉCIDÉ (A37, 2026-12-27, porteur, cloisonos#48)** : les fichiers statiques de l'interface web (`GET /` et ses fichiers) restent servis quand l'appliance n'est pas initialisée ; toutes les routes de l'API gardent le `503`. Ces fichiers sont publics, identiques pour tous et sans donnée ; les servir n'atteint ni `cloison-authd` ni aucune route. L'interface peut ainsi afficher « Appliance non initialisée : créez le compte initial sur la console », distinct de l'API indisponible, ce qu'elle ne peut pas faire si sa propre page reçoit le `503`.

Un parent d'objets automatiques : `{id, uuid, kind: "tunnel", name, enclave: {id, uuid, name}, any, peers: [{name, addresses, resolved_at, next_resolution_at, failures, stale}], objects: [{kind: "alias"|"rule", name, description, anchor, managed_by, managed_by_id, read_only, entries?}]}`. Désignation : nom, UUID (forme longue ou courte) ou identifiant numérique (**implémentée**, § 1).

**Clients actuels**, adaptés par cloisonos#46 : CLI (cloisonos#34, `internal/apiclient` : chemins de `internal/apiv0`, lecture RFC 9457 par `code`), interface web minimale (cloisonos#22 : `js/api.js`, chemin de base `/api/v0` en un seul endroit, lecture RFC 9457, `not_initialized`), tests de bout en bout (cloisonos#35), essai du banc (`bin/essai-image`, lab).

**Route d'état revue (A38.2, DÉCIDÉ 2026-12-27, porteur)**
- **Sans authentification** : état de santé minimal, l'« état global », pour les sondes des passerelles et des répartiteurs de charge et pour l'observabilité : `{"status": "healthy", "name": "<nom court>", "components": {"dns": "healthy", "ntp": "healthy", …}}`. Le nom court seulement, jamais le FQDN ni le port : il dit sur quel nœud une requête est arrivée.
- **Codes** :
  - `200` si l'état global est `healthy` ou `degraded` ;
  - `503` si un composant clé est `unhealthy`, **toujours avec le corps JSON** : il distingue ce `503` de celui d'une passerelle ou d'un répartiteur amont, qui n'en a pas (RFC 9110 § 15.6.4) ;
  - **réglable par l'exploitant** : `200` au lieu de `503` pour l'état `unhealthy`, quand une passerelle remplace les `503` par sa propre page, ou pour ne pas sortir du pool un nœud qui répond mais signale un service clé en défaut ;
  - **état minimal désactivable** : la route répond alors `204` sans corps aux requêtes non authentifiées, simple sonde TCP et TLS pour les passerelles et répartiteurs.
- **En-têtes** : `Content-Type: application/json` (sauf `204`), `Cache-Control: no-store` sur toutes les réponses d'état, `Retry-After` avec le `503`.
- **Avec authentification** (session, mTLS), et seulement dans ce cas : en plus, le détail (produit, version, flavor, FreeBSD, heure, DNS, NTP), l'**identifiant de machine** et l'**UUID de la machine virtuelle**.
- Avant l'initialisation : `503 not_initialized` inchangé (A37).
- PROPOSÉ : `Retry-After: 30` par défaut ; noms des réglages (`status.unhealthy_code`, `status.public`) à fixer dans la spécification OpenAPI.

| Client | Impact (ADR-0038) |
|---|---|
| Interface web | barre d'état : nom court ; page d'état : détail authentifié |
| CLI | `cloison status` : détail authentifié ; option d'état minimal sans session à étudier |
| Terraform/OpenTofu | source de données `cloisonos_status` : détail (mTLS) |
| Ansible | module `info` : détail (mTLS) |

## 8. Routes du MVP Flex (A32.24, DÉCIDÉ)
Toutes sous `/api/v0/`. Champs détaillés dans la spécification OpenAPI, à écrire.

| Méthode et chemin | Rôle |
|---|---|
| `GET /enclaves`, `GET /enclaves/{enclave}` | Enclaves en lecture seule dans le MVP : `system` (0), `mgmt` (1), `edge` (2), jamais supprimables (ADR-0025) ; Enclaves supplémentaires après le MVP |
| `GET /interfaces`, `GET /interfaces/{interface}` | interfaces, sélecteur appliqué, Enclave d'attribution, adresses, classes d'adresses (ADR-0037) |
| `PUT`, `PATCH /interfaces/{interface}` | adresses et classes d'adresses ; changer d'Enclave exige un redémarrage dans le MVP |
| `GET`, `POST /enclaves/{enclave}/tunnels` | liste et déclaration ; la déclaration génère et applique les règles automatiques (ADR-0034) et la configuration de `cloison-ikev2d` |
| `GET`, `PUT`, `PATCH`, `DELETE /enclaves/{enclave}/tunnels/{tunnel}` | `spec`, `status` (IKE_SA, CHILD_SA, pairs résolus), remplacement, modification, suppression |
| `GET`, `POST /enclaves/{enclave}/tunnels/{tunnel}/clients` | clients nomades : liste ; émission **sur CSR uniquement** (P-384), certificat d'un an signé par l'autorité émettrice de l'appliance (DÉCIDÉ le 2026-12-27 : pas de génération de clé sur l'appliance, ADR-0026 et ADR-0039) |
| `DELETE /enclaves/{enclave}/tunnels/{tunnel}/clients/{client}` | révocation immédiate ; motif facultatif `reason`, 255 caractères au plus, gardé à l'audit (DÉCIDÉ le 2026-12-27, A36 : corps JSON facultatif `{reason}` sur le `DELETE`, toléré par RFC 9110 § 9.3.5 ; pas de paramètre d'URL, qui finirait dans les journaux d'accès) |
| `GET /enclaves/{enclave}/tunnels/{tunnel}/clients/{client}/profile` | profil importable par le client Windows |
| `GET /pki/crl` | liste de révocation de l'intermédiaire « identités », publique et cachable. La racine n'a pas de route : la CLI l'obtient par la poignée de main (ADR-0018, révision du 2026-12-26) |
| `GET`, `POST /service-accounts`, `DELETE /service-accounts/{account}` | comptes de service des automates |
| `POST /service-accounts/{account}/certificates` | certificat mTLS de 24 h sur CSR |
| `POST /enclaves/{enclave}/tunnels` et suivantes, appelées par `cloison-init` | application de la déclaration `cloison:` : mêmes routes, aucune route propre |

`spec` d'un tunnel : `role` (`site-to-site` ou `nomad`), `transport` (`udp` ou `tcp`, sans repli), `local` (adresse), `remote` (adresses, préfixes ou noms DNS ; `["*"]` pour le mode ANY, nomade seulement), `port_forward` (port TCP supplémentaire, 0 par défaut), `authentication` (`certificate` par défaut ; `psk`, secret en écriture seule, **refusé pour un nomade et pour un `remote` ANY**, `400 invalid_field`, ADR-0019 et ADR-0034, 2026-12-27), `traffic_selectors` (`local` et `remote`), et pour un nomade `pool` (plage d'adresses virtuelles), `dns` (serveurs poussés au client), `limits` (mode ANY, ADR-0034). Profils de pairs (ADR-0008) : après le MVP.

## 8 bis. Évolutions proposées par l'interface web (A34, A35, 2026-12-27)
| Méthode et chemin | Rôle | Statut |
|---|---|---|
| `GET /audit` | journal d'audit : filtres par période, niveau, événement, compte, origine ; pagination par curseur (A32.19) ; réponse et **export en JSON uniquement** (ADR-0039) ; niveaux alignés sur les priorités syslog : à confirmer | PROPOSÉ |
| `GET /metrics/…` | métriques relayées par l'API vers l'agent Alloy local (`127.0.0.1:12345`), liste blanche de requêtes, mêmes authentification et audit que l'API ; jamais d'accès direct à Alloy (ADR-0040) | principe DÉCIDÉ, forme PROPOSÉ |
| règles de filtrage (après le MVP) | les règles automatiques (ADR-0034) sont rendues dans les mêmes collections que les règles de l'utilisateur, avec `read_only: true`, `managed_by` et une **catégorie** ; filtre et tri par type et par catégorie sur toutes les règles (`?category=`, `?sort=`) | DÉCIDÉ (principe), forme PROPOSÉ |

Opérations groupées dans l'interface web : confirmation par case à cocher, si l'utilisateur en a les droits ; suppression unitaire : saisie du nom (ADR-0039). Côté API, rien ne change : `X-Force-Delete` et `X-Force-Create` (A32.13).

## 9. Après le MVP
Perimeters et bindings (ADR-0005, ADR-0006), profils de pairs (ADR-0008), Enclaves supplémentaires, comptes et rôles, politiques d'accès (ADR-0028), versions de configuration et export Git signé, déverrouillage en mode dégradé (ADR-0015), réinitialisation depuis la console (ADR-0014), GéoIP et réputation (ADR-0035), certificats publics ACME, tâches asynchrones (`202`, `/api/v0/jobs/{id}`), RBAC par Enclave.

## 10. Correspondance avec les clients
Chaque route du référentiel a sa ligne ici (règle de travail ci-dessus, point 2 et 3) ; une case vide se lit « non évalué », un tiret « non concerné ».
| Ressource | CLI | Web | `cloison-init` (`cloison:`) | Terraform/OpenTofu | Ansible |
|---|---|---|---|---|---|
| session | `login`, `logout`, `whoami` | connexion | — | — (mTLS) | — (mTLS) |
| session : transport `cookie`, `X-CSRF-Token` (§ 6.1, A33) | aucun impact : `bearer` reste le défaut, la CLI n'envoie ni champ ni en-tête de plus, et `Authorization` l'emporte sur le cookie | connexion, déconnexion, rechargement (`whoami` rend `csrf_token`) ; seul client de ce transport | non concerné : socket local | non concerné : authentification mTLS, sans session | non concerné : authentification mTLS, sans session |
| révision A32 : préfixe `/api/v0/`, erreurs RFC 9457, tailles, désignation (cloisonos#46) | adaptée (`internal/apiclient` : chemins de `internal/apiv0`, erreurs lues par `code`, `not_initialized` distinct) ; désignation par nom et UUID court à reprendre dans les commandes à venir (`tunnel …`) | adaptée (`js/api.js` : `BASE = '/api/v0'`, lecture RFC 9457, `not_initialized`) | n'appelle pas encore l'API (déclaration en attente, aucune route de déclaration) ; noms de `cloison:` alignés sur § 1 | non concerné aujourd'hui : dépôt pas encore créé ; contrat à suivre à sa création (préfixe, `code` des erreurs, désignation par UUID) | non concerné aujourd'hui : dépôt pas encore créé ; même contrat (désignation par nom ou par UUID) |
| objets automatiques : `enclaves/automatic`, par Enclave, par tunnel (§ 7) | aucune commande encore : vue à ajouter avec `tunnel …` | aucune vue encore : règles automatiques en lecture seule dans le détail d'un tunnel (ADR-0039) | non concerné : vue en lecture seule, dérivée des tunnels | non concerné : vue dérivée de la ressource `cloisonos_tunnel`, rien à gérer | non concerné dans le MVP : lecture possible plus tard par le module `info` |
| `GET /` et fichiers de l'interface (§ 7) | aucun impact : la CLI n'appelle que les routes de l'API | l'interface elle-même ; affiche « appliance non initialisée » sur `503 not_initialized` (A37, DÉCIDÉ) | non concerné | non concerné : fichiers statiques, pas une ressource de l'API | non concerné : fichiers statiques, pas une ressource de l'API |
| status | `status` | page d'état | — | source de données `cloisonos_status` | module `info` |
| enclaves | `enclave list` | liste | `enclaves` | source de données | module `info` |
| interfaces | `interface list` | vue dédiée et interfaces de chaque Enclave (ADR-0039) | sélecteurs | source de données | module `info` |
| tunnels | `tunnel …` | liste, détail, règles automatiques en lecture seule | `tunnels` | ressource `cloisonos_tunnel`, import par UUID | module `tunnel` |
| clients nomades | `nomad …` | liste, émission sur CSR, révocation avec motif facultatif | — | ressource `cloisonos_nomad_client` | module `nomad_client` |

Colonnes Terraform et Ansible : périmètre minimal du MVP (ADR-0038). Les états Terraform reposent sur l'UUID ; Ansible désigne par nom ou par UUID.
