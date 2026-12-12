# Backlog

Priorités indicatives (P1 = prochain).

## P1 — Cadrage
- [ ] Faire arbitrer les propositions en attente ([open-questions.md](open-questions.md) §A).
- [ ] **ADR d'architecture consolidé** (Scaleway multi-AZ, ZFS, stack, Enclaves/Perimeters/binding, chaîne d'authentification VPN).
- [ ] **Matrice BP-028 → FreeBSD** : règles applicables, adaptations, niveau E, par flavor.
- [x] Recherche d'un nouveau nom : **CloisonOS** (ADR-0023, 2026-12-12).
- [ ] Recherche d'antériorité CloisonOS par un CPI (INPI/EUIPO/OMPI 9/42) ; réservation des domaines `cloisonos` et de l'org GitHub.

## P2 — Socle OS
- [ ] Inventaire de la base minimale : `src.conf` `WITHOUT_*`, justification binaire par binaire.
- [ ] Contrôle CI « aucun interpréteur dans l'image ».
- [ ] Liste des protocoles/algorithmes « jamais compilés » (livrable de conformité) ; options de build strongSwan, OpenSSL, OpenSSH.
- [ ] Pipeline poudriere + deux flavors (Flex/Locked) ; image immuable ; BEs ZFS.
- [ ] Étude du patchset CloisonOS Locked (sélection des durcissements HardenedBSD).
- [ ] Schéma des datasets ZFS et propriétés.

## P3 — Réseau
- [ ] Spécification du schéma déclaratif (Enclave, Perimeter, binding, tunnel, peer profile) et des validations API.
- [ ] Algorithme de dérivation TS/CHILD_SA/pf/BIRD depuis l'intention ; règles de priorité et détection de recouvrement.
- [ ] Gestion du pool FIB.
- [ ] Profils de pairs v1 + banc d'interop CI (FortiGate, Stormshield, Azure, AWS, Scaleway).
- [ ] Bascule multi-AZ Scaleway.

## P4 — Plateforme
- [ ] API Go (si validé) : RBAC par Enclave, audit, versions de config, export Git signé.
- [ ] CLI `cloison`.
- [ ] `cloison-init` : datasources, sous-ensemble cloud-config, namespace `cloison:`.
- [ ] `cloison-secretd` : protocole socket, politique par Enclave, cache scellé, rotation 2 slots.
- [ ] Console fermée TUI.
- [ ] Authentification web (SSO, passkeys, local + TOTP), console, API.
- [ ] Provider OpenTofu ; intégration AWX/Squest.
- [ ] Référentiel d'audit BP-028 + Lynis, rapports.

## P5 — Modules
- [ ] WAF (HAProxy + Coraza + CrowdSec).
- [ ] DNS, DHCP, NTP (choix d'implémentation).
- [ ] VPN d'accès distant IKEv2 (RFC 4739, EAP-RADIUS privacyIDEA, PIV).
