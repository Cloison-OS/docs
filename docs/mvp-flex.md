# MVP Flex : premier qcow2 testable de bout en bout

Arbitré par le porteur le 2026-12-26. Objectif : un premier qcow2 **CloisonOS Flex** testable qui démontre la vision de bout en bout. L'image est initialisée par `cloison-init` et la console, administrée par l'API, la CLI et une interface web minimale, cloisonnée en Enclaves, filtrée par pf et porte un VPN IPsec site à site et nomade.

Macro-tâche : [cloisonos#42](https://github.com/Cloison-OS/cloisonos/issues/42). Tailles relatives : P petit, M moyen, G gros.

## Arbitrages (2026-12-26)
1. **Enclaves dans le MVP**, en version minimale (J2) : les reporter obligerait à refaire les scripts rc, le placement de l'API et le pare-feu.
2. **Administration par l'API, la CLI et une interface web minimale** ; pas de console TUI dans le MVP. ~~Ni interface web ni console TUI~~ : **révisé le 2026-12-27** (porteur), voir ci-dessous.
3. **Premier démarrage par `cloison-init`** (version minimale, [ADR-0014](decisions/ADR-0014-cloison-init.md)) plutôt que par la console seule : il démontre l'initialisation déclarative, namespace `cloison:` compris. Le compte initial reste créé à la console (B29), jamais par cloud-init.
4. **Cibles** : qcow2 pour QEMU d'abord, vhdx pour Hyper-V par conversion. Mémoire : 4 Go au minimum (A58). L'import chez Scaleway vient après le MVP.
5. **VPN** : site à site et nomade, le client Windows étant validé.
6. **Jalon intermédiaire** : qcow2 de banc à la fin de J0, sans Enclaves ni VPN, non publié, pour éprouver la construction et le premier démarrage.

## Révision du 2026-12-27 : interface web minimale dans le MVP (porteur)
DÉCIDÉ : le MVP « 1 » comprend, en versions minimales de démonstration, **l'image et l'initialisation par la console**, **l'API**, **l'interface web**, **la CLI** et **le client nomade Windows** ; le provider Terraform/OpenTofu et la collection Ansible y restent en v0.x expérimentale (J4b). Le compte initial étant refusé à l'API (A13), la création d'un compte d'administration à la console (cloisonos#23) entre en J0. Périmètre de l'interface : jalon J4c, **DÉCIDÉ** le même jour.

## Révision du 2026-12-30 : Perimeters et adresses des interfaces dans le MVP (porteur)
DÉCIDÉ :
1. **Perimeters** en version minimale (ADR-0005) : la démonstration n'a pas de sens sans eux.
2. **Adresse d'une interface modifiable** par l'API, la CLI et l'interface web.
3. **BGP juste après le MVP** (ADR-0043).
4. **Trois scénarios cibles** pour les Perimeters : agences, nomades, clients aux plages identiques (ADR-0005).
5. **Nomades** dans une Enclave `nomad` dédiée, recommandée, ou dans `edge` pour les petites configurations (ADR-0044).

## Révision du 2026-12-31 : contrat de J4 (porteur, A52 à A55)
DÉCIDÉ :
1. **Contrat des routes de J4** : adresses, tunnels, nomades et Perimeters, [référentiel § 8 ter](architecture/api-routes.md#8-ter-contrat-de-j4--adresses-tunnels-nomades-perimeters-2026-12-31).
2. **Nomades** : dans `edge` d'abord, puis dans `nomad` ; les deux montages sont dans le MVP (ADR-0044). `nomad` est déclarée à l'initialisation (ADR-0025).
3. **Contrôle dans le noyau** de l'adresse intérieure de chaque poste, livré avec les nomades (ADR-0044).
4. **Une autorité par population de nomades**, émettrice de la mini-PKI ou externe (ADR-0026).
5. **Suites IKE et ESP** : une par défaut, une seconde sur choix explicite (ADR-0009), à éprouver avec des tunnels réels avant de les figer.
6. **Reporté après le MVP** : `cloison-ikev2d` sans root, redondance entre deux tunnels d'un même site, VLAN.

Interfaces nécessaires, administration comprise :

| Scénario (ADR-0005) | Nomades dans `edge` | Nomades dans `nomad` |
|---|---|---|
| Agences | 3 | sans objet |
| Nomades | 3 | 3 |
| Clients aux plages identiques | 4 | sans objet |
| Agences et nomades | 3 | 5 |

## J0 — Image qcow2 générique
| Tâche | Taille | Ticket |
|---|---|---|
| Construction scriptée de bout en bout, depuis une VM neuve créée à partir de l'image FreeBSD officielle | M | [lab#9](https://github.com/Cloison-OS/lab/issues/9) |
| Généralisation avant export : état d'initialisation, baux DHCP, journaux, `hostid`, entropie, PKI et certificat de l'API, enrôlements TOTP | M | [build#25](https://github.com/Cloison-OS/build/issues/25) |
| `cloison-init` minimal : NoCloud et ConfigDrive, `#cloud-config` sans secret, réseau, sélecteurs d'interfaces, `cloison:` validé | M | [cloisonos#8](https://github.com/Cloison-OS/cloisonos/issues/8) |
| Compte initial à la console : phrase de passe B29, TOTP, codes de secours | M | [cloisonos#17](https://github.com/Cloison-OS/cloisonos/issues/17) |
| Création d'un compte d'administration (`cloison-admin`) depuis le menu de la console, sur le modèle du compte initial : seul accès à l'API, à l'interface web et à la CLI (ajouté le 2026-12-27) | M | [cloisonos#23](https://github.com/Cloison-OS/cloisonos/issues/23) |
| Retrait de `flua`, nuageinit et de l'installateur de l'image finale | P | [build#13](https://github.com/Cloison-OS/build/issues/13) |
| Export : qcow2 compressé, `SHA256SUMS` signé, vhdx en option | P | [build#26](https://github.com/Cloison-OS/build/issues/26) |
| Essai d'un qcow2 neuf, piloté de l'extérieur | P | [lab#10](https://github.com/Cloison-OS/lab/issues/10) |

## J1 — Socle de sécurité
| Tâche | Taille | Ticket |
|---|---|---|
| Mini-PKI (A23) et cache scellé (A3), premier lot ; certificat de l'API émis par l'intermédiaire « services » | M | [cloisonos#37](https://github.com/Cloison-OS/cloisonos/issues/37) |
| La CLI épingle la racine de l'appliance (reprise des PR cloisonos#34 et #35) | P | [cloisonos#21](https://github.com/Cloison-OS/cloisonos/issues/21) |
| `cloison-secretd` minimal : cache scellé, KEK et mini-PKI hors de l'API, socket, KEK locale permise en Flex (réalisé, en revue le 2026-12-28 ; choix de mise en œuvre DÉCIDÉ, A44 et A45, ADR-0015 et ADR-0026) | M | [cloisonos#9](https://github.com/Cloison-OS/cloisonos/issues/9) |
| Spécification OpenAPI 3.1 et test de conformité des routes ([ADR-0038](decisions/ADR-0038-api-reference-contract-first.md)) | M | [cloisonos#45](https://github.com/Cloison-OS/cloisonos/issues/45) |
| Mise en conformité de l'API existante avec la révision A32 | M | [cloisonos#46](https://github.com/Cloison-OS/cloisonos/issues/46) |

Les données chiffrées par ZFS (ADR-0015, A4) sont hors MVP : le facteur KEK locale suffit en Flex.

## J2 — Enclaves par défaut
| Tâche | Taille | Ticket |
|---|---|---|
| `system` sans réseau, `mgmt` et `edge` en jails VNET, interfaces déplacées selon l'attribution de `cloison-init`, socket de l'API par `nullfs`, relais dans `mgmt` | G | [cloisonos#38](https://github.com/Cloison-OS/cloisonos/issues/38), [cloisonos#20](https://github.com/Cloison-OS/cloisonos/issues/20) |
| Rôle `enclaves` de l'image ; DNS et NTP dans `mgmt` avec le lien vers `edge` | M | [build#27](https://github.com/Cloison-OS/build/issues/27), [build#15](https://github.com/Cloison-OS/build/issues/15) |

## J3 — Pare-feu de base
| Tâche | Taille | Ticket |
|---|---|---|
| Politique pf par défaut (tout refusé, administration par `mgmt`, arbre d'ancres), alias et classes d'adresses par interface (ADR-0037) | M | [cloisonos#39](https://github.com/Cloison-OS/cloisonos/issues/39) |
| Magasin de configuration (avancé de J4 le 2026-12-29), routes et commandes des alias, des cases d'interface et des règles automatiques | G | [cloisonos#39](https://github.com/Cloison-OS/cloisonos/issues/39) |
| `cloison-pfd` : action dans le pf de l'Enclave, modification des alias à chaud | M | [cloisonos#39](https://github.com/Cloison-OS/cloisonos/issues/39) |
| `cloison-pfd` dans l'image | P | [build#28](https://github.com/Cloison-OS/build/issues/28) |

## J4 — VPN IPsec
| Tâche | Taille | Ticket |
|---|---|---|
| `cloison-ikev2d` : strongSwan durci, IKEv2 seul, VICI | G | [build#22](https://github.com/Cloison-OS/build/issues/22) |
| Relais TCP RFC 9329 (`cloison-ikev2-tcpd`) dans l'image | M | [helpers#5](https://github.com/Cloison-OS/helpers/issues/5), [build#28](https://github.com/Cloison-OS/build/issues/28) |
| Magasin des tunnels, `Manager` dans `cloison-apid`, routes de l'API, CLI, application de `cloison:` | G | [cloisonos#40](https://github.com/Cloison-OS/cloisonos/issues/40) |
| Démon `cloison-ipsecd` : pilote `cloison-ikev2d` depuis `system` ; l'API ne relit jamais un secret (DÉCIDÉ le 2026-12-30) | G | à ouvrir |
| Perimeters, version minimale (ajouté le 2026-12-30) | G | à ouvrir |
| Contrôle dans le noyau de l'adresse intérieure des postes (ajouté le 2026-12-31) | M | à ouvrir |
| Nomades dans `edge` (ajouté le 2026-12-31, avant `nomad`) | M | à ouvrir |
| Enclave `nomad`, facultative (ajouté le 2026-12-30) | M | à ouvrir |
| Adresses des interfaces par l'API et la CLI (ajouté le 2026-12-30) | M | à ouvrir |
| Autorités des nomades, internes et externes, avec leurs listes de révocation (ajouté le 2026-12-31) | G | à ouvrir |
| Suites IKE et ESP : conformité aux guides de l'ANSSI, tunnels réels avec les clouds (ajouté le 2026-12-31) | M | à ouvrir |
| Certificats des nomades (intermédiaire « identités »), export du profil Windows | M | [cloisonos#41](https://github.com/Cloison-OS/cloisonos/issues/41) |

## J4b — Provider et collection (après la révision de l'API, A32)
| Tâche | Taille | Ticket |
|---|---|---|
| Comptes de service et certificats mTLS de 24 h des automates | M | [cloisonos#47](https://github.com/Cloison-OS/cloisonos/issues/47) |
| Session d'opérateur pour Terraform et Ansible : durée demandée à la connexion, identifiants fournis par la CLI | P | [cloisonos#78](https://github.com/Cloison-OS/cloisonos/issues/78) |
| Provider Terraform/OpenTofu minimal : `cloisonos_status`, `cloisonos_tunnel`, `cloisonos_nomad_client`, import par UUID | M | [terraform-provider-cloisonos#1](https://github.com/Cloison-OS/terraform-provider-cloisonos/issues/1) |
| Collection Ansible `cloisonos.appliance` minimale : `info`, `tunnel`, `nomad_client`, modes `check` et `diff` | M | [ansible-collection-cloisonos#1](https://github.com/Cloison-OS/ansible-collection-cloisonos/issues/1) |

Ils n'utilisent que les routes du [référentiel](architecture/api-routes.md) ([ADR-0038](decisions/ADR-0038-api-reference-contract-first.md)).

**Statut (DÉCIDÉ 2026-12-27, porteur)** : provider et collection en **v0.x expérimentale**, distribués seulement en **pré-versions GitHub signées** (même chaîne de signature que le client Windows et l'image) ; pas de publication sur le Terraform Registry ni sur Ansible Galaxy avant l'API `v1` (ADR-0038 : `v0` instable).

## J4c — Interface web minimale (DÉCIDÉ 2026-12-27, après les routes de J1, J2 et J4)
Servie par l'API, sans ressource externe, sous CSP stricte, selon [ADR-0039](decisions/ADR-0039-web-interface.md) (mise en page hybride, mobile, densité réglable). Elle n'utilise que les routes du MVP.

| Tâche | Taille | Ticket |
|---|---|---|
| Socle : connexion (session par cookie, A33), appliance non initialisée, page d'état, navigation latérale, barre d'état, mobile, densité | M | [cloisonos#22](https://github.com/Cloison-OS/cloisonos/issues/22) (cloisonos#48) |
| Enclaves et interfaces : interfaces de chaque Enclave, vue dédiée de toutes les interfaces, route par défaut, en lecture ; cases des classes d'adresses, modifiables (ADR-0037, 2026-12-29) | M | [cloisonos#54](https://github.com/Cloison-OS/cloisonos/issues/54) |
| Tunnels : liste, détail (état IKE_SA et CHILD_SA, pairs résolus), règles automatiques en lecture seule ; déclaration et suppression avec validation à blanc (`dry_run`) et confirmation par le nom | M | [cloisonos#55](https://github.com/Cloison-OS/cloisonos/issues/55) |
| Clients nomades : liste, émission sur CSR, téléchargement du profil Windows, révocation avec motif facultatif | M | [cloisonos#56](https://github.com/Cloison-OS/cloisonos/issues/56) |

Hors J4c : journaux d'audit (route après le MVP), métriques par Alloy (ADR-0040), comptes et rôles. L'adresse des interfaces et les Perimeters s'y ajoutent (2026-12-30) ; écrans à définir.

## J5 — Validation et pré-version
| Tâche | Taille | Ticket |
|---|---|---|
| Banc de bout en bout : qcow2 neuf, `cloison-init`, compte initial à la console, site à site avec `ike0`, nomade Windows (UDP 4500, TCP 443), ping et DNS, parcours de l'interface web dans un navigateur sans interface, tunnel déclaré par Terraform puis vu par Ansible, la CLI et l'interface web | M | [lab#11](https://github.com/Cloison-OS/lab/issues/11) |
| Contrôles : BP-028, Lynis, sans interpréteur, sans SSH | M | [build#29](https://github.com/Cloison-OS/build/issues/29) |
| Client nomade Windows v0.0.1 (version finale signée), profil importé depuis l'appliance, TCP et UDP | P | [client-windows#6](https://github.com/Cloison-OS/client-windows/issues/6) |
| Guide d'installation et de premier démarrage | P | [docs#80](https://github.com/Cloison-OS/docs/issues/80) |
| Pré-version `v0.0.1-rc.1` de l'image, après validation du porteur | P | [build#30](https://github.com/Cloison-OS/build/issues/30) |

## Chemin critique
J0 et J1 avancent en parallèle. J2 conditionne J3 et J4. J4b suit J4 (routes des tunnels) et cloisonos#46 ; J4c suit les routes de J1, J2 et J4, son socle avance en parallèle. J5 vient en dernier.

## MVP « 2 » (après validation des premières couches)
Préparé après la validation de l'ensemble des couches du MVP Flex (décision du porteur, 2026-12-27). Premier contenu acté : second facteur des nomades, certificat à clé non exportable puis TOTP en EAP-GTC par PAM local, et règles anti-Evil Twin côté client (ADR-0019, ADR-0033 ; cloisonos#69). Le MVP Flex garde l'authentification des nomades par certificat seul.

## Hors MVP
Locked, poudriere, interface web au-delà de J4c, console TUI, BGP/BIRD (juste après le MVP), GéoIP et réputation, dépôts, WAF, multi-AZ, OpenBao, données chiffrées par ZFS, datasources HTTP de `cloison-init`.
