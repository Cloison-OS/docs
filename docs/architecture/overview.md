# Vue d'ensemble de l'architecture

Statuts entre crochets : [DÉCIDÉ], [PROPOSÉ], [HYPOTHÈSE], [OUVERT]. Détails et justification dans les ADR.

## 1. Couches

```
┌──────────────────────────────────────────────────────────────────┐
│ Clients d'admin : cloison (CLI), Web UI, provider OpenTofu       │
│ AWX / Squest, export Git signé                                   │
├──────────────────────────────────────────────────────────────────┤
│ API / control plane (Go, dans system, socket Unix) [DÉCIDÉ]      │
│  RBAC par Enclave, validation d'intention, audit, versions config│
├──────────────────────────────────────────────────────────────────┤
│ Helpers privilégiés minimaux (Rust ou C audité, Capsicum)        │
│  pf, ifconfig, jails, FIB  [PROPOSÉ]                             │
├──────────────────────────────────────────────────────────────────┤
│ Enclaves (VNET jails) [DÉCIDÉ]                                   │
│  0 system (hôte) │ 1 mgmt │ 2 edge │ ops │ tenant-* │ svc-*      │
│  Dans chaque Enclave : Perimeters (FIB), pf, BIRD2, strongSwan,  │
│  modules (WAF HAProxy+Coraza+CrowdSec, DNS, DHCP, NTP)           │
├──────────────────────────────────────────────────────────────────┤
│ cloison-secretd (secrets en mémoire, cache scellé) [DÉCIDÉ cible]│
├──────────────────────────────────────────────────────────────────┤
│ FreeBSD RELEASE/STABLE + patchset CloisonOS minimal (Locked)     │
│ ZFS (boot environments, datasets durcis) [PROPOSÉ]               │
└──────────────────────────────────────────────────────────────────┘
```

## 2. Composants

| Composant | Rôle | Statut |
|---|---|---|
| FreeBSD | Base OS | DÉCIDÉ |
| ZFS | BEs, datasets `readonly`/`exec=off`/`setuid=off`, chiffrement natif, checksums | PROPOSÉ (recommandé) |
| pf | Filtrage, NAT/BINAT, tags, `rtable` ; VNET-aware | DÉCIDÉ (implicite au modèle Enclave) |
| BIRD2 | BGP, BFD ; table par tunnel, pipes filtrés vers tables de Perimeter | DÉCIDÉ (stack) ; étagement PROPOSÉ |
| strongSwan (`cloison-ikev2d`) | Dernière version, IKEv2 uniquement, compilé sans IKEv1 ni algorithmes faibles ; injection des secrets via VICI ; TCP (RFC 9329) par `cloison-ikev2-tcpd` (Rust, processus séparé), transport explicite par terminaison | DÉCIDÉ (ADR-0019) |
| if_ipsec | Tunnels route-based, une interface par reqid | PROPOSÉ |
| HAProxy + Coraza + CrowdSec | Module WAF | DÉCIDÉ (périmètre fonctionnel initial) |
| DNS / DHCP / NTP | Modules | DÉCIDÉ (principe), implémentations non choisies |
| API Go | Control plane dans `system`, socket Unix, TLS terminé dans l'API ; relais L4 Go dans `mgmt` | DÉCIDÉ (ADR-0013, ADR-0025 § 5) |
| `cloison` | CLI | DÉCIDÉ (nom) |
| `cloison-init` | Init cloud-init compatible + namespace `cloison:` | DÉCIDÉ |
| `cloison-secretd` | Light vault ; version minimale : cache scellé, KEK et mini-PKI, séparés de l'API (ADR-0015) | DÉCIDÉ (cible et version minimale) |
| Lynis + contrôles BP-028 maison | Audit natif continu | PROPOSÉ |
| poudriere | Builder (seul endroit avec interpréteurs) | DÉCIDÉ |

## 3. Chaîne de déploiement as-code (PRA)

```
OpenTofu ──► infra CSP (VPC, instances, Flexible IP)
   │
   ├──► dépôt des secrets dans OpenBAO                         [PROPOSÉ]
   │
   └──► user-data #cloud-config + cloison: (socle, sans secret)  [DÉCIDÉ]
             │
             ▼
        cloison-init (premier boot)
             ├─ vérifie la signature de la dernière bonne config [PROPOSÉ]
             ├─ applique la config via l'API (mêmes validations)
             └─ token wrappé à usage unique ─► OpenBAO ─► cloison-secretd [PROPOSÉ]
             ▼
        Firewall opérationnel et conforme dès le premier boot
```

Principe DÉCIDÉ : rebuild « à la dernière bonne configuration connue » ; cloud-init porte le socle, jamais de secret ; OpenTofu porte ce qui implique des secrets.

## 4. Hypothèse de déploiement initiale [HYPOTHÈSE]

Deux instances FreeBSD dans un VPC **Scaleway**, sur **deux AZ**, chacune avec une **Flexible IP** (IPv4 + IPv6). Une Flexible IP est zonale : pas de VIP partagé inter-AZ, donc un tunnel par nœud côté pair. Cluster **actif/passif** [DÉCIDÉ, 2026-12-30] ; mécanisme de bascule en partie [OUVERT] ([ADR-0043](../decisions/ADR-0043-multipath-tunnel-active-passive.md)).

## 5. Hiérarchie des objets (résumé)

```
Enclave ──┬── Tunnels (IKEv2, peer profile, session BGP/BFD)
          ├── Perimeters (default + n) : interfaces, prefixes, exposures, NAT, routes, policies
          └── Bindings  (Tunnel × Perimeter, mode shared|dedicated, filtres import/export)
```

Voir [object-model.md](object-model.md) et [routing.md](routing.md).
