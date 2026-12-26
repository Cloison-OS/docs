# Référentiel des routes de l'API

Référentiel parent de toutes les intégrations ([ADR-0038](../decisions/ADR-0038-api-reference-contract-first.md)) : CLI, interface web, console, `cloison-init`, provider Terraform/OpenTofu, collection Ansible. **Toute évolution d'une intégration met d'abord ce référentiel à jour.**

État au 2026-12-26 : code de `cloisonos` au commit `3f8ee85`. Statuts : **implémentée** (dans le code, conforme), **DÉCIDÉ** (arbitré, pas encore codé), **PROPOSÉ** (à réviser, numéros R1… de la révision A32).

## 1. Conventions générales

| # | Convention | Statut |
|---|---|---|
| — | Préfixe de version `/v0/` ; `v0` instable jusqu'au MVP (ADR-0038) | implémentée |
| — | TLS 1.3 seulement, terminé par l'API dans `system` ; relais L4 dans `mgmt` avec en-tête PROXY v2 (ADR-0025 § 5) | implémentée |
| — | Désignation d'un objet par son identifiant numérique **ou** son UUID : `/v0/enclaves/2/tunnels/42` = `/v0/enclaves/<uuid>/tunnels/<uuid>` (ADR-0034) | implémentée (lecture) |
| — | Chemins calqués sur la hiérarchie des objets ; la route `/enclaves` porte les appels globaux (ADR-0034, révision du 2026-12-24) | DÉCIDÉ |
| — | JSON seulement (`Content-Type: application/json`), décodage strict : champ inconnu, second objet ou type de contenu différent refusés ; corps borné à 4 Kio | implémentée |
| — | En-têtes de sécurité sur toute réponse : HSTS, `nosniff`, `no-referrer`, COOP et CORP `same-origin` ; sous `/v0/` : CSP fermée et `Cache-Control: no-store` | implémentée |
| — | Méthode non admise sur une route connue : `405` avec `Allow` ; route inconnue : `404`, en JSON | implémentée |
| — | Erreur : `{"error": "<code>", "message": "<texte>"}` | implémentée |
| R1 | Erreurs au format **RFC 9457** (`application/problem+json` : `type`, `title`, `status`, `detail`), en gardant le champ `code` stable pour les clients ; liste des champs fautifs pour les erreurs de validation | PROPOSÉ |
| R2 | Noms des champs en `snake_case` ; dates en RFC 3339 UTC ; durées en secondes entières | PROPOSÉ (déjà suivi) |
| R3 | **Forme d'une ressource** : `id`, `uuid`, `name` (unique dans son parent), `spec` (état voulu, inscriptible), `status` (état observé, lecture seule), `meta` (`version`, `created_at`, `updated_at`, `managed_by` pour les objets automatiques) | PROPOSÉ |
| R4 | **Écritures** : `POST` sur la collection crée (l'API attribue `id` et `uuid`) ; `PUT` sur l'objet remplace la `spec` entière, idempotent ; `DELETE` supprime ; pas de `PATCH` dans le MVP | PROPOSÉ |
| R5 | **Concurrence** : `ETag` sur chaque objet (= `meta.version`) ; `If-Match` exigé par `PUT` et `DELETE`, `412` en cas de conflit | PROPOSÉ |
| R6 | **Validation à blanc** : `?dry_run=true` sur toute écriture ; même validation, même réponse, rien n'est appliqué (`plan` de Terraform, mode `check` d'Ansible) | PROPOSÉ |
| R7 | **Recherche par nom** : `?name=` sur les collections, pour Ansible et l'import Terraform ; pagination `?limit=` et `?cursor=` | PROPOSÉ |
| R8 | **Secrets en écriture seule** : un champ secret (PSK, clé) est accepté à l'écriture, jamais relu ; la lecture rend seulement `"set": true` et l'empreinte de version | PROPOSÉ |
| R9 | **Application synchrone** dans le MVP : la réponse d'une écriture arrive une fois la configuration appliquée (pf, VICI) ou refusée ; opérations longues en tâches (`202`, `/v0/jobs/{id}`) après le MVP | PROPOSÉ |
| R10 | **Audit** de chaque écriture, refus et validation à blanc compris, sans secret | PROPOSÉ (déjà suivi pour les sessions) |

## 2. Authentification

| # | Mode | Statut |
|---|---|---|
| — | **Session humaine** : `POST /v0/session` (compte local + TOTP ou code de secours), jeton `Bearer` de 15 min (60 min au plus), seule son empreinte SHA-256 est gardée ; membres du groupe `cloison-admin` seulement, compte initial refusé (ADR-0018) | implémentée |
| — | Échecs indistincts, délai plancher de 1,5 s, 10 échecs par 5 min par origine et par compte saisi, `429` avec `Retry-After` | implémentée |
| R11 | **Automates (Terraform, Ansible, `cloison-init` hors démarrage)** : certificat client mTLS de 24 h au plus, émis par l'intermédiaire « identités » à un **compte de service** ; pas de session TOTP (ADR-0018, ADR-0026) | PROPOSÉ (mTLS DÉCIDÉ dans son principe) |
| R12 | **`cloison-init`** : au premier démarrage, il appelle l'API par le socket Unix local, avec une identité de démarrage valable jusqu'à la fin de l'initialisation ; mêmes routes et mêmes validations que les autres clients, aucune route propre | PROPOSÉ |
| R13 | **RBAC par Enclave** (backlog P4) : après le MVP ; dans le MVP, `cloison-admin` a tous les droits | PROPOSÉ |

## 3. Routes implémentées

| Méthode et chemin | Authentification | Rôle | Réponse |
|---|---|---|---|
| `POST /v0/session` | aucune | ouvre une session : corps `{user, password, code}` | `201` `{token, expires_at, second_factor, recovery_codes_left?}` ; `401` indistinct ; `429` ; `503` si `cloison-authd` est indisponible |
| `DELETE /v0/session` | session | ferme la session, révoque le jeton | `204` |
| `GET /v0/whoami` | session | identité de la session | `200` `{user, second_factor, recovery_codes_left?, expires_at}` |
| `GET /v0/status` | session | état de l'appliance | `200` `{product, version, flavor, freebsd, time, time_sync, dns: {state, probe}}` |
| `GET /v0/automatic` | session | tous les objets automatiques, en lecture seule (ADR-0034) | `200` `{parents: [...]}` |
| `GET /v0/enclaves/{enclave}/automatic` | session | ceux d'une Enclave | `200`, ou `404` si l'Enclave est inconnue |
| `GET /v0/enclaves/{enclave}/tunnels/{tunnel}/automatic` | session | ceux d'un tunnel | `200`, ou `404` |
| `GET /` (hors `/v0/`) | aucune | fichiers statiques de l'interface web, CSP stricte | — |

Un parent d'objets automatiques : `{id, uuid, kind: "tunnel", name, enclave: {id, uuid, name}, any, peers: [{name, addresses, resolved_at, next_resolution_at, failures, stale}], objects: [{kind: "alias"|"rule", name, description, anchor, managed_by, managed_by_id, read_only, entries?}]}`.

**Clients actuels** : CLI (PR cloisonos#34 : `login`, `whoami`, `status`, `logout`), interface web minimale (cloisonos#22), test de bout en bout (cloisonos#35).

## 4. Routes prévues pour le MVP Flex (révision A32)

### Enclaves (R14)
| Méthode et chemin | Rôle | Statut |
|---|---|---|
| `GET /v0/enclaves` | liste ; les trois Enclaves par défaut `system` (0), `mgmt` (1), `edge` (2) toujours présentes | PROPOSÉ |
| `GET /v0/enclaves/{enclave}` | détail, interfaces attribuées et état | PROPOSÉ |
| `POST`, `PUT`, `DELETE` | Enclaves supplémentaires : **hors MVP** ; les trois par défaut ne sont jamais supprimables (ADR-0025) | PROPOSÉ |

### Interfaces (R15)
| Méthode et chemin | Rôle | Statut |
|---|---|---|
| `GET /v0/interfaces` | interfaces physiques, sélecteur appliqué, Enclave d'attribution (écrite par `cloison-init`) | PROPOSÉ |
| `GET /v0/interfaces/{interface}` | détail, adresses, classes d'adresses (ADR-0037) | PROPOSÉ |
| `PUT /v0/interfaces/{interface}` | adresses et classes d'adresses ; le changement d'Enclave exige un redémarrage dans le MVP | PROPOSÉ |

### Tunnels (R16)
| Méthode et chemin | Rôle | Statut |
|---|---|---|
| `GET /v0/enclaves/{enclave}/tunnels` | liste, `?name=` | PROPOSÉ |
| `POST /v0/enclaves/{enclave}/tunnels` | déclaration ; génère et applique les règles automatiques (ADR-0034) et la configuration de `cloison-ikev2d` | PROPOSÉ |
| `GET /v0/enclaves/{enclave}/tunnels/{tunnel}` | `spec`, `status` (IKE_SA et CHILD_SA, pairs résolus) | PROPOSÉ |
| `PUT /v0/enclaves/{enclave}/tunnels/{tunnel}` | remplacement de la `spec` | PROPOSÉ |
| `DELETE /v0/enclaves/{enclave}/tunnels/{tunnel}` | suppression, objets automatiques compris | PROPOSÉ |

`spec` d'un tunnel (R17, PROPOSÉ) : `role` (`site-to-site` ou `nomad`), `transport` (`udp` ou `tcp`, sans repli), `local` (adresse), `remote` (adresses, préfixes ou noms DNS ; `["*"]` pour le mode ANY, nomade seulement), `port_forward` (port TCP supplémentaire, 0 par défaut), `authentication` (`certificate` par défaut ; `psk` avec un secret en écriture seule, R8), `traffic_selectors` (`local` et `remote`, préfixes), et pour un nomade `pool` (plage d'adresses virtuelles), `dns` (serveurs poussés au client), `limits` (mode ANY, valeurs de l'ADR-0034).

### Clients nomades (R18)
| Méthode et chemin | Rôle | Statut |
|---|---|---|
| `GET /v0/enclaves/{enclave}/tunnels/{tunnel}/clients` | clients nomades d'un tunnel | PROPOSÉ |
| `POST /v0/enclaves/{enclave}/tunnels/{tunnel}/clients` | émission : CSR du client (P-384) ou génération sur l'appliance ; certificat d'un an par l'intermédiaire « identités » | PROPOSÉ |
| `DELETE /v0/enclaves/{enclave}/tunnels/{tunnel}/clients/{client}` | révocation immédiate (liste de révocation) | PROPOSÉ |
| `GET /v0/enclaves/{enclave}/tunnels/{tunnel}/clients/{client}/profile` | profil importable par le client Windows (racine, adresse, ports, paramètres) | PROPOSÉ |

### PKI (R19)
| Méthode et chemin | Rôle | Statut |
|---|---|---|
| `GET /v0/pki/root` | certificat racine, sans authentification : la CLI ne l'accepte qu'après comparaison avec l'empreinte affichée à la console | PROPOSÉ (méthode à confirmer par la reprise de cloisonos#34) |
| `GET /v0/pki/crl` | liste de révocation de l'intermédiaire « identités » | PROPOSÉ |

### Comptes de service (R20)
| Méthode et chemin | Rôle | Statut |
|---|---|---|
| `GET`, `POST /v0/service-accounts` | comptes de service des automates (Terraform, Ansible) | PROPOSÉ |
| `POST /v0/service-accounts/{account}/certificates` | émission d'un certificat mTLS de 24 h sur CSR | PROPOSÉ |
| `DELETE /v0/service-accounts/{account}` | suppression, certificats révoqués | PROPOSÉ |

## 5. Après le MVP
Perimeters et bindings (ADR-0005, ADR-0006), profils de pairs (ADR-0008), Enclaves supplémentaires, comptes et rôles, politiques d'accès (ADR-0028), versions de configuration et export Git signé, déverrouillage en mode dégradé (ADR-0015), GéoIP et réputation (ADR-0035), certificats publics ACME, tâches asynchrones, RBAC par Enclave.

## 6. Correspondance avec les clients

| Ressource | CLI | Web | `cloison-init` (`cloison:`) | Terraform/OpenTofu | Ansible |
|---|---|---|---|---|---|
| session | `login`, `logout`, `whoami` | connexion | — | — (mTLS) | — (mTLS) |
| status | `status` | page d'état | — | source de données `cloisonos_status` | module `info` |
| enclaves | `enclave list` | liste | `enclaves` | source de données | module `info` |
| interfaces | `interface list` | — | sélecteurs | source de données | module `info` |
| tunnels | `tunnel …` | — | `tunnels` | ressource `cloisonos_tunnel`, import | module `tunnel` |
| clients nomades | `nomad …` | — | — | ressource `cloisonos_nomad_client` | module `nomad_client` |

Colonnes Terraform et Ansible : périmètre minimal envisagé pour le MVP (ADR-0038), à confirmer après la révision.
