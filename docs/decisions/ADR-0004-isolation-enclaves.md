# ADR-0004 — Isolation : Enclaves (VNET jails)

- **Statut** : DÉCIDÉ (VNET jails, nom « Enclave ») ; conventions de nommage PROPOSÉ
- **Liens** : [object-model.md](../architecture/object-model.md), ADR-0005

## Contexte
Besoin client fort d'un équivalent **VRF / vDom FortiGate** : séparer sur un même équipement administration (« vDom root »), exploitants, clients, applications/services — sans namespaces Linux.

## Options
- **FIB** (`net.fibs`, `setfib`) : VRF-lite, isolation partielle (pf, ARP, sockets partagés).
- **VNET jails** : pile réseau complète et indépendante par jail ; interfaces déplacées ; pf VNET-aware ; instances BIRD2/strongSwan/HAProxy par espace ; inter-espace via epair filtrés ; `rctl`, datasets ZFS, délégation.

## Décision
**VNET jails comme unité d'isolation, nommées « Enclave »**. FIB réutilisées à l'intérieur d'une Enclave (ADR-0005).

## Conventions [PROPOSÉ]
`enclave0`/`root` (admin, API, audit, non supprimable), `ops`, `tenant-<nom>`, `svc-<nom>`. Noms écartés : Realm, Bastion, Domain.

## Conséquences
Multi-tenant natif (absent d'OPNsense) ; cloisonnement de l'administration (argument BP-028/SecNumCloud) ; API `POST /enclaves`, attribution d'interfaces/politiques/modules par Enclave.
