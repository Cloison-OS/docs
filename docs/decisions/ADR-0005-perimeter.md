# ADR-0005 — Perimeter : portée intra-Enclave (FIB)

- **Statut** : DÉCIDÉ (concept, nom, caractère obligatoire, `default`) ; modèle par intention = HYPOTHÈSE de travail ; pool FIB = PROPOSÉ
- **Liens** : [object-model.md](../architecture/object-model.md), ADR-0006

## Contexte
Le porteur veut une portée plus riche que la « zone » FortiGate : CIDR sources/cibles, BINAT, routes, règles, avec des routes à portée déterminée (non globales à l'Enclave).

## Décision
- Objet **Perimeter** : interfaces/VLAN, préfixes, FIB dédiée, NAT/BINAT, règles, services. Hiérarchie **Enclave → Perimeter → objets**.
- **Obligatoire** ; un Perimeter **`default`** auto par Enclave (non supprimable, nom/existence read-only, deny-all à la création).
- Mécanismes : `ifconfig … fib N`, `pf … rtable N`, BIRD2 `kernel` par table + `pipe` filtrés, `setfib`.

## Rejeté
« Area » (OSPF), « Space » (vague). « Sector » cité en alternative.

## Proposé
Pool de FIB par Enclave alloué par l'API (`net.fibs` fixé au boot).

## Hypothèse de travail
Modèle par intention : `remote_prefixes`, `exposures` (`local`, `binat`), `policies` ; l'API dérive CHILD_SA/TS (TS locaux post-NAT), pf, routes, audit.

## Révision du 2026-12-30 (DÉCIDÉ, porteur, [ADR-0044](ADR-0044-pf-if-ipsec-nat.md))
Le NAT et le BINAT d'un Perimeter s'appliquent sur son **interface locale**, pas sur l'interface du tunnel : deux Perimeters de même plage locale ne se mélangent pas.

## Révision du 2026-12-30 : Perimeters dans le MVP (DÉCIDÉ, porteur, A50)
Une version minimale des Perimeters entre dans le MVP : ils portent l'intérêt de la solution. `remote_prefixes` et `exposures` restent donc sur le Perimeter, jamais sur le tunnel. Contenu exact de cette version : à arbitrer après essai.
