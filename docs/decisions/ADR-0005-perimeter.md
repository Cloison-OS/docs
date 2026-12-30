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

## Révision du 2026-12-30 : un Perimeter identifie une population (porteur, A51)
DÉCIDÉ :
1. **Un Perimeter identifie une population au sens réseau** et lui associe règles, services et routes. Le tunnel appartient à l'Enclave ; une même population peut venir de **plusieurs tunnels**.
2. **Version minimale du MVP** : interfaces physiques, une FIB par Perimeter, `remote_prefixes`, `exposures`, BINAT, règles d'autorisation, binding `shared`, nomades compris. Pas de VLAN pour l'instant.
3. **`cloison-enclave` génère et applique** les règles et les routes, en revérifiant tout ce que l'API a enregistré. L'API ne fait que demander.
4. **Suppression en service** admise, avec aperçu et saisie du nom : elle coupe les connexions du Perimeter.
5. **Une modification qui touche le trafic coupe les connexions du Perimeter** ; sinon une connexion désormais interdite resterait ouverte.

Scénarios cibles du MVP (DÉCIDÉ) :

| Scénario | Montage |
|---|---|
| Agences | deux tunnels de sites, une population, un LAN |
| Nomades | deux tunnels, deux populations aux droits différents, un même LAN |
| Clients aux plages identiques | un Perimeter et un LAN par client, séparés par BINAT et FIB |

PROPOSÉ, à confirmer après essai :
- `remote_prefixes` porté par chaque **binding** plutôt que par le Perimeter : une source n'est admise que par son tunnel ;
- plusieurs Perimeters peuvent atteindre une même interface locale, si leurs sources ne se recouvrent pas ;
- un même préfixe par deux tunnels d'un Perimeter est refusé dans le MVP.

L'essai du 2026-12-30 (FreeBSD 15.2 `GENERIC`, clés manuelles) a montré le troisième scénario en IPv4 et en IPv6, avec ajout et retrait à chaud. Il a aussi montré que `net.fibs` se relève à chaud dans une jail VNET, contrairement à ce qui est écrit plus haut.
