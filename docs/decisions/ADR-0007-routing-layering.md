# ADR-0007 — Étagement du routage BGP/BFD

- **Statut** : parenté Enclave → Tunnels/BGP/BFD **DÉCIDÉ** ; étagement détaillé **PROPOSÉ**
- **Liens** : [routing.md](../architecture/routing.md)

## Contexte
BGP/BFD dépend du tunnel, mais les Perimeters doivent porter le routage.

## Proposition
- **Enclave** : ASN, router-id, profils BGP (timers, TCP-AO/MD5, max-prefix) et BFD.
- **Tunnel** : session BGP (voisin /31 de transit, ASN distant) + BFD.
- **Binding** : filtres import (défaut `remote_prefixes`) / export (défaut `exposures` post-BINAT), local-pref, communities, préférence entre tunnels redondants.
- BIRD2 : table par tunnel → `pipe` filtrés → table/FIB par Perimeter.
- `dedicated` : session par tunnel dans la SA `default` (défaut) ou par binding (cloisonnement du plan de contrôle).

## Révision du 2026-12-30 (PROPOSÉ, [ADR-0043](ADR-0043-multipath-tunnel-active-passive.md))
La session BGP appartient au **chemin**, un par nœud du cluster, et non plus au tunnel. La préférence entre nœuds vient du rôle actif ou passif, pas du binding.
