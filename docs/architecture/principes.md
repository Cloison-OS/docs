# Principes de CloisonOS

Doctrine, invariants et conventions du projet, à lire avant de proposer un changement, puis l'[index des décisions](../decisions/README.md) et les [questions ouvertes](../open-questions.md). En cas d'écart, les ADR de [docs/decisions/](../decisions/README.md) font foi. Tickets, demandes de fusion et licence des contributions : [CONTRIBUTING](https://github.com/Cloison-OS/.github/blob/main/CONTRIBUTING.md).

## Projet

- **CloisonOS** : distribution routeur/firewall dérivée de **FreeBSD**, durcie (cible **SecNumCloud**, **ANSSI BP-028 niveau E** adapté à FreeBSD), **API First**, déployée as-code. Slogan : « No need for a plan B ».
- Stack : FreeBSD RELEASE/STABLE, ZFS, pf, BIRD2, strongSwan (IKEv2 seul). Pas de VPN SSL. Modules : WAF (HAProxy + Coraza + CrowdSec), DNS, DHCP, NTP.
- Isolation : **Enclave** (VNET jail) → **Perimeter** (FIB, portée de routage/NAT/filtrage) ← **binding** (mode `shared` | `dedicated`) → **Tunnel**.
- Releases : **CloisonOS Flex** (durcissement par configuration) / **CloisonOS Locked** (durcissement compilé).
- Outils : CLI `cloison`, démons `cloison-*` (`cloison-init`, `cloison-secretd`), API en Go (ADR-0013).
- Phase : **développement**. Jalon en cours : [MVP Flex](../mvp-flex.md), premier qcow2 testable de bout en bout ; aucune image publiée.

## Doctrine « zéro improvisation »

1. **Tout est déclaré, validé, tracé.** L'API calcule les mécanismes (TS IPsec, reqid, FIB, règles pf, filtres BIRD) à partir d'une **intention** ; l'humain ne manipule jamais les mécanismes à la main.
2. **Refuser à la déclaration, jamais découvrir en production.** Toute incompatibilité (mode non supporté par un pair, recouvrement de préfixes, suite crypto non conforme) est rejetée par l'API avec un message clair.
3. **Aucun effet de bord.** Une action destructive montre d'avance ce qu'elle coupe (`?dry_run=true`), demande une confirmation et est auditée.
4. **Ce qui n'est pas compilé ne peut pas être activé.** Le durcissement compilé prime sur l'option désactivée.
5. **Sortir du cadre est possible, jamais invisible** (ex. profil `custom` marqué « non validé » dans l'audit ; flavor Flex jamais présentée comme conforme BP-028 E).
6. **Reconstruire plutôt que réparer** : en Locked, le recours est le rebuild à la dernière bonne configuration connue.

## Invariants (DÉCIDÉ)

- Base **FreeBSD** (NixOS rejeté).
- **Aucun protocole ni algorithme faible ou obsolète proposé ou compilé** : pas d'IKEv1, DES/3DES, MD5, SHA-1, DH < 2048… Suites **ANSSI** uniquement, **aucune dégradation** : un pair non conforme est refusé à la déclaration. Vaut pour **Flex et Locked**.
- **Pas de VPN SSL.**
- **Aucun interpréteur sur l'appliance** (python, perl, ruby, node, tcl) : uniquement sur le builder poudriere. Réduction maximale de la surface (`src.conf` `WITHOUT_*` massif, inventaire justifié binaire par binaire).
- **Enclave = VNET jail.** **Perimeter obligatoire** ; `default` créé automatiquement par Enclave, non supprimable. Un Perimeter = **une population** : réseaux distants portés par chaque binding, interface locale par chaque exposure, une FIB par interface LAN ; recouvrements ambigus refusés à la déclaration (ADR-0005, ADR-0006, 2026-12-31).
- **Aucun trafic de tunnel par un lien entre Enclaves**, chiffré ou déchiffré, nomades compris (ADR-0006).
- **Les tunnels ne quittent jamais le Perimeter `default`** : SA 0/0 permanente, seul l'ICMP echo-request vers la sonde `203.0.113.254/32` est autorisé, le reste est rejeté et journalisé.
- **Enclaves par défaut** (ADR-0025) : `system` (ID 0, l'hôte, aucune interface), `mgmt` (ID 1, administration), `edge` (ID 2, WAN), jamais supprimables ; `nomad`, facultative, déclarée à l'initialisation. Adresses modifiables par l'API ; sur `mgmt`, retour automatique sans confirmation en 5 min. Mono-interface : rattachée à `mgmt`, DHCP accepté, adresses RFC 1918 uniquement. Sélecteurs d'interfaces : `byMAC`, `byOrder`, `byName`, `byAddress` (CIDR).
- **Secrets d'intégration générés** par l'appliance (ADR-0026) ; saisie manuelle soumise au contrôle de robustesse, contournable par une option explicite (`ignore_strength_check`), toujours visible dans l'audit. Mini-PKI dans `cloison-secretd` (A23 : AC par cluster ou appliance, racine et intermédiaires services/identités, P-384, CLI épinglant la racine), PKI/secrets externes OpenBao/Vault en cible. Rôles Keys/Secrets/Certificates Administrators : comptes locaux non fédérés, TOTP ou passkey.
- Modes de binding : **`shared`** (SA partagée, routage par tag, défaut) et **`dedicated`** (SA dédiée, séparation cryptographique). `strict`, `passthrough`, `transparent` sont **rejetés**.
- **Aucun secret dans cloud-init.** Cache local scellé de secrets **toujours** présent ; `cloison-secretd` cible. Clés (A3, A4, ADR-0015) : AES-256-GCM, DEK → KEK par appliance → facteur (TPM, pair, Transit, opérateur), second facteur obligatoire en cluster ; données chiffrées par ZFS natif avec la KEK, déverrouillées après le démarrage ; KEK locale seule refusée en Locked.
- **Pas de break-glass en Locked** ; recours = reconstruction à la dernière bonne configuration connue.
- **Aucun SSH** (ADR-0029, remplace ADR-0027) : sshd ni livré ni activable, Flex comme Locked ; SSH seulement sur le banc de préparation. Administration par l'**API** (comptes locaux et fédérés) et la **console** des fournisseurs/hyperviseurs (série, noVNC/KVM, Proxmox), console réservée aux **comptes locaux + TOTP** (brise-glace), avec **codes de secours** à usage unique.
- **Heure** (ADR-0030) : **ntpd-rs**, **NTS obligatoire** (aucun NTP non authentifié), démon dans `mgmt`, sortie Internet par un lien inter-Enclave filtré vers `edge` ; serveurs par défaut `ntp1` à `ntp6.rdem-systems.com`, sortie limitée à 45.13.156.0/29 et 2a00:6420:ffff:ffff::/125 (TCP 4460, UDP 123).
- **DNS de la plateforme** (ADR-0031) : **DNS over TLS** (TCP 853) vers FDN, `ns0.fdn.fr` (80.67.169.12) et `ns1.fdn.fr` (80.67.169.40), sortie limitée à ces deux /32 et aux deux /128 IPv6 équivalents ; DoT strict sans repli en clair, validation DNSSEC locale par `local-unbound`, serveurs NTS dans `/etc/hosts`.
- **API** (ADR-0013, ADR-0025 § 5, ADR-0018) : **Go**, dans `system` sur **socket Unix** seulement ; relais **L4** en Go dans `mgmt`, le **TLS se termine dans l'API** ; helpers privilégiés C/Rust sous Capsicum. Humains : compte local + TOTP ou OIDC device flow → jeton de **15 min** (60 au plus) ; automatisation : mTLS courte durée ou OIDC client credentials ; jetons statiques en Flex seulement. Identifiants vérifiés par **`cloison-authd`** (helper C root, PAM `cloison-api`) ; seuls les membres de **`cloison-admin`** sont admis, jamais le compte initial.
- **Profil TLS** (ADR-0009) : TLS 1.3 seulement ; AES-256-GCM et AES-128-GCM ; X25519MLKEM768, P-384, P-256 ; ECDSA P-384. Imposé par compilation (module FIPS 140-3 de Go, `godebug fips140=on`), pas par configuration.
- **Signature IKEv2** (ADR-0009) : **RFC 7427 obligatoire** (SHA-2 ≥ 256 bits) ; méthode 1 (RSA avec SHA-1) refusée, sans exception, Flex comme Locked. FortiClient VPN gratuit (méthode 1 seulement) n'est pas pris en charge.
- **Suites IKE et ESP** (ADR-0009, 2026-12-31) : `aes256gcm16-prfsha384-ecp384` et `aes256gcm16-ecp384` par défaut, une seule suite proposée ; `aes256-sha384-ecp384` en IKE sur choix explicite, tunnels de sites seulement ; IKE 2 h 30, ESP 50 min. Conformité ANSSI point par point et tunnels réels à vérifier avant de les figer dans le code.
- **Interface d'administration** (ADR-0032) : seulement API (TCP 443), écho ICMP et SNMPv3 (`cloison-snmpd`, v3 seul, MIB standard en lecture seule, MIB privées sous l'OID d'entreprise 68176, demande IANA à faire). Sources : plages privées de B13 seulement, **compilées**, non paramétrables.
- **Noms** (ADR-0022) : tout composant non standard, écrit par nous ou recompilé avec durcissement, s'appelle `cloison-*` (ntpd-rs durci → `cloison-ntpd`).
- **VPN nomade** (ADR-0019) : IKEv2 par **strongSwan durci** (`cloison-ikev2d`, Libreswan écarté) ; IKEv2 et ESP sur TCP (**RFC 9329**) par **`cloison-ikev2-tcpd`**, processus séparé en **Rust** (le noyau FreeBSD ne met pas l'ESP dans TCP) ; TCP ou UDP **explicite** par terminaison, sans repli ni hybride. SHA-1 toléré seulement dans la détection de NAT d'IKEv2 (ADR-0009).
- **Nomades** (ADR-0019, ADR-0044, 2026-12-31) : aucune interface par poste ; Enclave `nomad` recommandée, ou `edge` ; **une autorité par population**, émettrice de la mini-PKI par défaut, ou PKI interne de l'entreprise cliente, aucun format d'identité imposé ; poste désigné par émetteur et numéro de série ; adresse intérieure contrôlée dans le noyau ; tunnels indiscernables refusés.
- **Règles automatiques par tunnel** (ADR-0034) : générées côté **Enclave** sur le trafic **chiffré** (le Perimeter filtre ensuite le déchiffré), restreintes à un **alias** des sources du tunnel, en **lecture seule** et rattachés à l'UUID du parent ; section « Automatiques » visible ; UDP : ESP, 500, 4500 ; TCP : 4500 par défaut, option Port Forward (443) ; `remote: "*"` → ANY avec limitations. Objets en double notation (identifiant numérique incrémental et UUID, acceptés par l'API, la CLI et le web) ; ancres pf en identifiants numériques, `cloison/enclaves/<id>/tunnels/<id>` (limite de 63 caractères de pf).
- **GéoIP et réputation** (ADR-0035) : « CloisonOS Geo.IP » et « CloisonOS Rep.IP », alias natifs `geoip` et `iprep`, centraux ; listes distribuées comme les paquets de l'OS (**paquets signés et versionnés**, sources communautaires redistribuables recompilées par nos soins, aucune source directe) ; corrections locales éditables ; trois derniers deltas conservés, delta de plus de 20 % refusé, `0.0.0.0/0` interdit ; filtre de source des tunnels en mode ANY porté par le tunnel, règles automatiques toujours en lecture seule ; réduction du bruit, jamais une authentification.
- **Dépôts** (ADR-0036) : accès par **certificat mTLS** seulement, après une inscription qui ne demande qu'un CSR (interface, CLI, API, ou site pour l'air gap) ; niveau **gratuit** limité à la mise à jour d'une appliance, **synchronisation de dépôt** (miroirs Pulp, Foreman) réservée au niveau **souscrit** ; correctifs de sécurité jamais bloqués ; sel embarqué et preuve de travail **rejetés** ; statistiques anonymes, aucune donnée de l'intégration ; à terme exposés seulement par CloisonOS devant des buckets Scaleway privés (accès privé du VPC). Clés P-384 seulement ; inscription gratuite limitée à une par jour et trois par an par adresse ; autorités et frontal intégrés au service API, CLI et web de l'appliance.
- **Classes d'adresses par interface** (ADR-0037) : premier niveau de filtrage, après les seules règles indispensables, toujours visibles ; chaque interface choisit les classes de sources qu'elle refuse, sans rôle LAN ou WAN ; contenu réglable par des alias partagés (`RFC_`, `NET_`, `SYS_`) définis dans `system` ; macro-groupes Private Networks, Public Networks, Bogon Networks, Extended considered public addresses, Extended considered private addresses.
- **L'API est le référentiel parent** (ADR-0038) : CLI, web, console, `cloison-init`, provider Terraform/OpenTofu et collection Ansible n'utilisent que ses routes. **Toute évolution d'une intégration met d'abord à jour le [référentiel des routes](api-routes.md)**, puis l'API, puis les clients ; une PR qui touche une route sans le référentiel est incomplète. Pour chaque route : impact sur l'interface web et la CLI évalué, prise en charge par le provider Terraform/OpenTofu et la collection Ansible prévue (ticket lié) ou « non concerné », le tout noté dans la table de correspondance du référentiel (ADR-0038, révision du 2026-12-27). Chaque livraison de l'API ajoute ses cas au jeu d'attaques du banc (`bin/attaque-api`, lab#19) : sécurité, limites de débit, robustesse.
- **Client nomade Windows, « CloisonOS VPN »** (ADR-0033) : cœur **strongSwan** (service Windows), ESP en espace utilisateur avec **Wintun**, **interface légère** ; TCP par `cloison-ikev2-tcpd` en mode client ; authentification par **certificat** pour démarrer, méthode cible à arbitrer ; interface de phase zéro en **PowerShell avec WPF**, installée sous `Program Files`, distribuée depuis les versions GitHub en **`.msi`** et **`.zip`** dès la v0.0.1 (CI GitHub), signature vérifiée avant toute installation, clé hors CI (jamais `irm | iex`, `TEMP` ni SFX 7-Zip) ; v1 compilée, MSI complet ; révision du 2026-12-23 : interface refondue (thèmes, étapes, Paramètres), profils fournis par la passerelle, importés ou supprimés par l'interface avec élévation, seul le nom affiché (`label`) libre ; DNS du tunnel appliqué par le service (interface Wintun + NRPT, DNS partagé) ; zone par défaut `cloison.internal` (`.local` rejeté) ; cible 20 à 100 Mbit/s, 1 Gbit/s au plus, limite native : charon sous Windows.
- **Authentification des nomades** (ADR-0019, ADR-0033, révisions du 2026-12-27) : certificat à clé non exportable puis TOTP en **EAP-GTC vérifié par la pile PAM locale** (RFC 4739), sans RADIUS ; **anti-Evil Twin** : racine et identité de la passerelle épinglées dans le profil, aucune PSK pour un nomade, jamais d'EAP seul ; vérification du second facteur par **connecteurs modulaires** (RADIUS, NPS : cible future à discuter).
- **Interface web** (ADR-0039) : navigation latérale et cartes de détail, mobile cible réelle, densité réglable ; règles automatiques en lecture seule parmi les règles de l'utilisateur ; clients nomades sur CSR seulement ; export JSON seulement.
- **Métriques** (ADR-0040, révisé le 2026-12-28) : un **collecteur du projet** dans le socle, au format Prometheus, servi par l'API authentifiée (pull) ; **Alloy réduit** en module optionnel (envoi des métriques, journaux et traces, archivage S3), jamais joint directement ; ni stockage, ni requête, ni réception de séries.
- **PKI et coffres externes** (ADR-0015, ADR-0026, révisions du 2026-12-27) : l'appliance reste l'**autorité émettrice** (Tier 3), sauf pour les populations de nomades à autorité externe (2026-12-31) ; connecteurs **modulaires**, sans toucher au socle ; **OpenBao** seule cible externe officielle.
- **JSON strict** (ADR-0041) : tout corps JSON est lu borné (plafond absolu de 2 Mio), analysé en I-JSON (UTF-8 seul, pas d'octet nul, entiers sûrs, aucune extension), clés en double et champs inconnus refusés, types stricts, validé par le schéma de la route, puis re-sérialisé avant le gestionnaire ; aucun code, langage ni requête n'est jamais interprété.
- **En-têtes HTTP** (A43) : standard quand une norme existe ; sinon `CloisonOS-<DOMAINE>-<Nom>` (`CloisonOS-API-*` ; `HTTP`, `ALLOY` réservés), jamais `X-` ; en-têtes `CloisonOS-*` inattendus refusés à l'entrée ; CORS jamais ouvert.
- **TOTP natif** sur tous les comptes permettant de gérer ou d'accéder à l'appliance, **compte initial compris, console comprise** (aucune exception).
- Nommage : produit **CloisonOS**, CLI **`cloison`** (sans suffixe `ctl`), démons préfixés **`cloison-`** (ADR-0022, révision du 2026-12-12). AegiX OS est **REMPLACÉ** par CloisonOS (ADR-0023).

## Conventions de statut

| Statut | Sens |
|---|---|
| **DÉCIDÉ** | Validé explicitement par le porteur du projet. |
| **PROPOSÉ** | Proposition non encore validée par le porteur. Ne jamais la présenter comme une décision. |
| **HYPOTHÈSE** | Hypothèse de travail retenue pour avancer, sans validation formelle. |
| **REJETÉ** | Écarté, avec la raison. Ne pas re-proposer sans élément nouveau. |
| **REMPLACÉ** | Supplanté par une décision ultérieure (le document indique laquelle). |
| **OUVERT** | Question sans réponse, à instruire. |

Règles :
- Ne jamais transformer un PROPOSÉ en DÉCIDÉ sans validation explicite du porteur ; consigner la date et la source.
- Respecter les remplacements : en cas de doute, l'ADR le plus récent fait foi, et les journaux de [docs/history/](../history/2026-12-11-design-session.md) donnent l'ordre chronologique.
- Une décision modifiée donne un **nouvel ADR** ou une section « Révision » datée ; on ne réécrit pas l'historique. Mettre à jour l'index et `open-questions.md` dans le même changement.

## Proposer une évolution

1. Lire l'[index des décisions](../decisions/README.md) (statuts), les [questions ouvertes](../open-questions.md) et le [glossaire](../glossary.md).
2. Les questions ouvertes sont les arbitrages attendus du porteur : les présenter avec **une recommandation**, pas une liste d'options neutres.
3. Les travaux identifiés sont dans le [backlog](../backlog.md) ; jalon en cours : [MVP Flex](../mvp-flex.md) (2026-12-26).
4. **Vérifier** toute affirmation dépendant de l'état du monde (versions, support RFC 8229, état HardenedBSD, offres cloud) avant de l'écrire : les notes datent du 2026-12-11.

## Rédaction

- Rédaction en **français**, identifiants techniques en **anglais** (`Enclave`, `Perimeter`, `binding`, `shared`, `remote_prefixes`, `exposures`…).
- Texte **concis, précis, argumenté**, avec une recommandation tranchée.
- Relier chaque proposition aux exigences : BP-028 niveau E, SecNumCloud, délai de patch CVE, PRA, intégration OpenTofu / Ansible-AWX / Squest / Kubernetes / OpenBao.
- Les configurations sont décrites par **intention** (YAML déclaratif) ; l'API dérive les mécanismes.

## Pièges connus

- `default` désigne le **Perimeter** par défaut ; le profil de pair « default » de la liste initiale est **proposé** à renommer `generic-ikev2` pour éviter la confusion.
- La sonde `203.0.113.254/32` (TEST-NET-3) doit être annoncée en BGP et acceptée par les filtres du pair (risque de filtre bogon) ; elle est surchargeable par Enclave.
- Les VPN cloud (Azure route-based, AWS, Scaleway) n'offrent qu'une paire de SA : **`dedicated` impossible** face à eux.
- WebAuthn exige un **FQDN** (RP ID) ; impossible sur console série/noVNC.
- Le nombre de FIB (`net.fibs`) se relève à chaud dans une jail VNET mais ne redescend pas : pool alloué par l'API.

## Structure

```
README.md            vision, plan du corpus
docs/glossary.md
docs/brand/          kit de logo, couleurs, typographie
docs/architecture/   principes (ce fichier), overview, object-model, routing, ipsec-interop, security-model, api-routes
docs/decisions/      ADR-0001 … ADR-0044 + index
docs/open-questions.md
docs/backlog.md
docs/mvp-flex.md     ligne du MVP Flex (jalons J0 à J5, tickets)
docs/history/        journal chronologique de la conception
```
