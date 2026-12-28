# CloisonOS

> **No need for a plan B.**

CloisonOS est une distribution **routeur/firewall dérivée de FreeBSD**, durcie pour une cible **SecNumCloud** et le guide **ANSSI BP-028 niveau E (Élevé)**, adapté à FreeBSD. Elle se positionne comme une alternative à OPNsense, mais :

- **moins modulaire, plus déterministe** : doctrine « zéro improvisation » ;
- **API First** : tout passe par l'API (CLI `cloison`, provider OpenTofu, AWX/Squest), jamais par édition manuelle de fichiers ;
- **durcissement compilé** : ce qui n'est pas compilé ne peut pas être activé (pas d'IKEv1, pas de suites faibles, pas d'interpréteurs sur l'appliance) ;
- **déployée as-code** : image immuable construite as-code, configuration initiale par `cloison-init` (cloud-init compatible), secrets tirés depuis OpenBAO ;
- **multi-tenant natif** : isolation par **Enclaves** (VNET jails, équivalent vDom FortiGate) et portées de routage/filtrage par **Perimeters** (FIB).

Stack de base : FreeBSD RELEASE/STABLE, ZFS, pf, BIRD2 (BGP, BFD), strongSwan (IKEv2 uniquement). Pas de VPN SSL. Modules optionnels : WAF (HAProxy + Coraza + CrowdSec), DNS, DHCP, NTP.

Deux flavors de release : **CloisonOS Flex** (durcissement par configuration) et **CloisonOS Locked** (durcissement compilé).

## État du projet

En **développement** : premiers composants en cours dans l'organisation GitHub Cloison-OS (`cloisonos`, `build`, `helpers`, `lab`, `client-windows`), jalon [MVP Flex](docs/mvp-flex.md). Aucune image n'est encore publiée. Ce corpus consigne l'intégralité des échanges de conception du 2026-12-11, puis la recherche du nom du 2026-12-12 (AegiX OS → CloisonOS), avec leur statut exact (décidé, proposé, rejeté, ouvert).

## Plan du corpus

| Fichier | Contenu |
|---|---|
| [docs/architecture/principes.md](docs/architecture/principes.md) | Principes : doctrine, règles non négociables, conventions de statut et de rédaction |
| [docs/brand/](docs/brand/README.md) | Identité visuelle : kit de logo (SVG, PNG, ICO), couleurs, typographie, règles d'usage |
| [docs/glossary.md](docs/glossary.md) | Glossaire des termes CloisonOS |
| [docs/architecture/overview.md](docs/architecture/overview.md) | Vue d'ensemble : couches, composants, chaîne de déploiement |
| [docs/architecture/object-model.md](docs/architecture/object-model.md) | Modèle Enclave → Perimeter ← binding → Tunnel, règles, exemples YAML |
| [docs/architecture/routing.md](docs/architecture/routing.md) | Étagement du routage BGP/BFD, BIRD2, FIB |
| [docs/architecture/ipsec-interop.md](docs/architecture/ipsec-interop.md) | Interop IPsec : cloud (Azure, AWS, Scaleway) et profils de pairs |
| [docs/architecture/security-model.md](docs/architecture/security-model.md) | Secrets, privilèges, authentification, console, sauvegarde/rollback |
| [docs/decisions/](docs/decisions/README.md) | ADR, un par sujet, avec statut |
| [docs/open-questions.md](docs/open-questions.md) | Questions ouvertes et propositions en attente de validation |
| [docs/backlog.md](docs/backlog.md) | Travaux identifiés |
| [docs/history/2026-12-11-design-session.md](docs/history/2026-12-11-design-session.md) | Journal chronologique de la session de conception, avec les remplacements |
| [docs/history/2026-12-12-naming-session.md](docs/history/2026-12-12-naming-session.md) | Journal de la recherche du nouveau nom (AegiX OS → CloisonOS) |

## Outillage visé

Côté client : OpenTofu, Ansible CLI + AWX, Squest, Kubernetes, OpenBAO.

## Contrôles

`python3 -I scripts/check_docs.py` (bibliothèque standard uniquement), lancé par la CI sur chaque PR :
liens relatifs et ancres, ADR (nom, numérotation continue, titre, statut, présence dans l'index),
plage d'ADR des principes, ADR cités par les questions ouvertes et hygiène des fichiers (UTF-8, LF,
espaces en fin de ligne).

## Contribuer

Voir [CONTRIBUTING](https://github.com/Cloison-OS/.github/blob/main/CONTRIBUTING.md) et les [principes](docs/architecture/principes.md).

## Licence

[BSD-2-Clause](LICENSE). Le nom CloisonOS et ses logos en sont exclus : voir [MARQUES.md](MARQUES.md).
