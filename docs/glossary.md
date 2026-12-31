# Glossaire

| Terme | Définition |
|---|---|
| **CloisonOS** | Nom du produit depuis le 2026-12-12 (ADR-0023), ex-« AegiX OS », ex-« FWA ». Slogan « No need for a plan B ». |
| **Cloisonnement** | Terme ANSSI de séparation des systèmes ; principe porté par les Enclaves et les Perimeters, et origine du nom du produit. |
| **Flex** | Flavor de release à durcissement par configuration (minimum compilé). Jamais présentée comme conforme BP-028 E. |
| **Locked** | Flavor de release à durcissement compilé ; seule une marge de configuration raisonnable reste ouverte. |
| **Enclave** | Unité d'isolation, implémentée par un **VNET jail** : pile réseau complète (interfaces, routes, ARP, pf, sysctl). Équivalent vDom FortiGate. Enclaves par défaut, non supprimables (ADR-0025) : `system` (ID 0, l'hôte, sans interface), `mgmt` (ID 1, administration), `edge` (ID 2, WAN). `nomad`, facultative : terminaisons nomades. Conventions proposées pour les autres : `ops`, `tenant-<nom>`, `svc-<nom>`. |
| **Perimeter** | Portée à l'intérieur d'une Enclave qui identifie une **population** : d'où elle vient (bindings), ce qu'elle peut joindre (exposures), par quels services (policies). Routes dans une **FIB** par interface LAN. Obligatoire. Plus large que la « zone » FortiGate. |
| **Perimeter `default`** | Créé automatiquement dans chaque Enclave ; non supprimable ; nom et existence en lecture seule ; deny-all à la création ; socle permanent de chaque tunnel (SA 0/0 + sonde). |
| **Tunnel** | Tunnel IPsec IKEv2 rattaché à une Enclave ; porte la session BGP/BFD et un profil de pair. |
| **Binding** | Objet reliant un Tunnel et un Perimeter (relation N:N), portant le **mode**, les réseaux distants (`remote_prefixes`) et, plus tard, la portée des routes (filtres import/export). |
| **`shared`** | Mode de binding : SA partagée (TS 0/0 hérité de `default`), classement par tag pf selon CIDR source/destination. Mode par défaut. |
| **`dedicated`** | Mode de binding : CHILD_SA dédiée (if_ipsec / reqid) par binding, séparation cryptographique. Impossible face aux VPN cloud. |
| **Sonde (`probe`)** | `203.0.113.254/32` (TEST-NET-3, RFC 5737), loopback par Enclave, surchargeable ; seule cible autorisée (ICMP echo-request) dans `default`. |
| **`cloison.internal`** | Zone DNS par défaut embarquée (ADR-0033, révision du 2026-12-23) ; `icmp.cloison.internal` désigne la sonde. `.internal` est réservé par l'ICANN aux usages privés ; `.local` (mDNS) est rejeté. |
| **CloisonOS VPN** | Nom du client nomade Windows (ADR-0033, révision du 2026-12-23) ; service `cloison-nomade`. |
| **`remote_prefixes`** | Préfixes distants déclarés sur un **binding** : la population admise par ce tunnel. |
| **`exposures`** | Ressources locales exposées par un Perimeter, chacune sur une `interface`, avec `binat` optionnel (identité vue par le pair). Les TS locaux sont calculés post-NAT. |
| **`require_mode`** | Attribut proposé de Perimeter (`dedicated`) exigeant la séparation cryptographique ; refuse les tunnels cloud. |
| **Autorité émettrice** | Intermédiaire de la mini-PKI (Tier 3) qui signe sur CSR. Une par population de nomades, sous l'intermédiaire « identités » (ADR-0026). |
| **Autorité externe** | PKI interne de l'entreprise cliente (AD CS, par exemple) : certificats de sa racine et de trois intermédiaires au plus, chargés sans leur clé privée. L'appliance admet ainsi des postes dont elle n'émet pas les certificats (ADR-0026, 2026-12-31). |
| **Peer profile** | Profil de pair au niveau tunnel décrivant ses capacités (TS, CHILD_SA, routage, BFD, suite crypto). |
| **Profil (CLI)** | Profil d'appliance de la CLI `cloison` (ADR-0018, révision du 2026-12-27) : adresse de l'API, nom vérifié, empreinte de la racine et compte par défaut, sans secret ; créé au premier login réussi. À distinguer du *peer profile*. |
| **`on_delete: rebind_default`** | Abandonné (ADR-0006, 2026-12-30) : un Perimeter se supprime en service, avec aperçu et saisie du nom. |
| **`cloison`** | CLI d'administration (humains). |
| **`cloison-init`** | Agent Go d'initialisation, compatible avec un sous-ensemble de `#cloud-config`, avec namespace `cloison:`. |
| **`cloison-secretd`** | « Light vault » Go : secrets en mémoire, politique par Enclave, cache OpenBAO, cache local scellé. |
| **DEK / KEK** | Data Encryption Key / Key Encryption Key (hiérarchie proposée pour le cache scellé). |
| **Pepper** | Valeur compilée par release, proposée comme facteur additionnel HKDF, jamais comme clé seule. |
| **Dernière bonne configuration connue** | Configuration déclarative signée et versionnée servant de cible au rebuild (PRA). |
| **Console fermée** | Menu TUI sans shell, accessible par console CSP (série, KVM, noVNC). |
| **Compte brise-glace** | Compte initial défini par cloud-init (hash) ; TOTP obligatoire, console comprise (décidé) ; proposé : console uniquement, codes de secours, alerte + rotation forcée. À distinguer du *break-glass Locked* (procédure de récupération root), rejeté. |
| **BP-028** | Guide ANSSI de configuration sécurisée (Linux), cible niveau E (Élevé), à transposer à FreeBSD. |
