# ADR-0005 — Perimeter : portée intra-Enclave (FIB)

- **Statut** : DÉCIDÉ (concept, nom, caractère obligatoire, `default` ; modèle du MVP : population, sources par binding, interface par exposure, une FIB par interface LAN, 2026-12-31 ; premier lot, 2027-01-01) ; taille du pool de FIB = PROPOSÉ
- **Liens** : [object-model.md](../architecture/object-model.md), [ADR-0006](ADR-0006-ipsec-attachment-model.md), [contrat des routes](../architecture/api-routes.md#8-ter5-perimeters)

## Contexte
Le porteur veut une portée plus riche que la « zone » FortiGate : CIDR sources/cibles, BINAT, routes, règles, avec des routes à portée déterminée (non globales à l'Enclave).

## Décision
- Objet **Perimeter** : interfaces/VLAN, préfixes, FIB dédiée, NAT/BINAT, règles, services. Hiérarchie **Enclave → Perimeter → objets**.
- **Obligatoire** ; un Perimeter **`default`** auto par Enclave (non supprimable, nom/existence read-only, deny-all à la création).
- Mécanismes : `ifconfig … fib N`, `pf … rtable N`, BIRD2 `kernel` par table + `pipe` filtrés, `setfib`.

## Rejeté
« Area » (OSPF), « Space » (vague). « Sector » cité en alternative.

## Proposé
Pool de FIB par Enclave alloué par l'API (~~`net.fibs` fixé au boot~~ : il se relève à chaud, révision du 2026-12-31).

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

PROPOSÉ, à confirmer après essai (**DÉCIDÉ** le 2026-12-31, voir la révision suivante) :
- `remote_prefixes` porté par chaque **binding** plutôt que par le Perimeter : une source n'est admise que par son tunnel ;
- plusieurs Perimeters peuvent atteindre une même interface locale, si leurs sources ne se recouvrent pas ;
- un même préfixe par deux tunnels d'un Perimeter est refusé dans le MVP.

L'essai du 2026-12-30 (FreeBSD 15.2 `GENERIC`, clés manuelles) a montré le troisième scénario en IPv4 et en IPv6, avec ajout et retrait à chaud. Il a aussi montré que `net.fibs` se relève à chaud dans une jail VNET, contrairement à ce qui est écrit plus haut.

## Révision du 2026-12-31 : modèle des Perimeters du MVP (DÉCIDÉ, porteur, A52)
Elle prime sur ce qui précède.

1. **Un Perimeter est une population.** Il dit d'où elle vient (`bindings`), ce qu'elle peut joindre (`exposures`) et par quels services (`policies`). Il n'a plus de liste d'interfaces ni de préfixes distants à lui.
2. **Les réseaux distants sont portés par chaque binding** (`remote_prefixes`) : une source n'est admise que par le tunnel qui la déclare. Un tunnel nomade n'en déclare pas, son pool en tient lieu ; il est alors le seul binding de son Perimeter.
3. **L'interface locale est portée par chaque exposure** (`interface`). Plusieurs Perimeters peuvent citer la même.
4. **Une FIB par interface LAN**, et non plus par Perimeter : réseaux de l'interface, une route de retour par source vers son tunnel, identités BINAT. Elle ne contient pas de route par défaut : un Perimeter ne donne pas accès à Internet dans le MVP.
   - **LAN partagé** : les Perimeters qui le citent ajoutent leurs routes à la même FIB ; en retirer un n'ôte que les siennes.
   - **LAN dédié** : un seul Perimeter le cite. Deux LAN dédiés peuvent porter la même plage.
5. **Refusés à la déclaration** :
   - le même réseau distant, ou deux réseaux qui se recouvrent, par deux tunnels d'un même Perimeter ;
   - des réseaux distants qui se recouvrent entre Perimeters qui citent le même LAN ;
   - un même couple (réseau distant, identité vue par le pair) dans deux Perimeters.

   Un partenaire dont la plage recouvre celle d'une agence demande donc un LAN dédié.
6. **Étanchéité** : une connexion appartient au tunnel par lequel elle est entrée. Un Perimeter n'ouvre jamais l'accès aux adresses de l'appliance, même contenues dans une exposure.
7. **Portée** : toute Enclave qui a des interfaces, sauf `mgmt` et `system`, qui n'ont que `default`. `default` est entièrement en lecture seule dans le MVP (A54).
8. **`policies` autorise, ne refuse jamais** : tout est refusé par défaut, donc l'ordre des règles ne compte pas.
9. **Une interface reçoit sa FIB dès son adressage** (A54), si elle ne porte ni la passerelle de l'Enclave ni l'adresse d'un tunnel ; les autres restent dans la FIB de l'Enclave. Deux interfaces qui ont leur FIB peuvent porter la même plage, et la même adresse, avant même d'être citées par un Perimeter. À livrer avec le lot des Perimeters : jusque-là, tout recouvrement dans une Enclave reste refusé.

PROPOSÉ : une interface qui reçoit ensuite une passerelle ou un tunnel revient dans la FIB de l'Enclave ; les contrôles de recouvrement sont rejoués, et la demande est refusée si un Perimeter la cite.

Sur un LAN partagé, les machines du LAN sont jointes par toutes les populations qui le citent : si elles ne doivent pas avoir de serveur commun, il faut un LAN dédié à chacune.

**`net.fibs`** se relève à chaud dans une jail VNET et ne redescend pas (essayé). PROPOSÉ : 128 FIB à la création de l'Enclave, relevées au besoin, 4 096 au plus.

**Après le MVP** : VLAN, binding `dedicated`, sortie Internet, règles de refus, redondance déclarée entre deux tunnels d'un même site, traduction de la source.

## Révision du 2027-01-01 : premier lot livré (DÉCIDÉ, porteur, A60)
Livré dans Flex (cloisonos#98) : une table de routage par interface LAN, et l'objet Perimeter pour les tunnels de sites. Les tunnels n'existent pas encore dans le produit : toute création est refusée jusqu'à leur lot.

1. **Délai** : un changement, une suppression ou une révocation s'applique dans la minute. Un déclenchement immédiat, commun avec l'adressage des interfaces, est à livrer avant les tunnels ; le contrôle de chaque minute reste. **Livré depuis** : quelques secondes ([ADR-0025](ADR-0025-bootstrap-default-enclaves.md), révision du 2027-01-02).
2. **Nomades** : un Perimeter qui cite un tunnel nomade est enregistré, puis signalé en échec (`failed`) jusqu'au lot des nomades. Rien n'est ouvert.
3. **Adressage d'`edge`** : tout changement ferme un instant tous les Perimeters de l'Enclave, puis les remet. Leurs connexions sont coupées.
4. **Interface en DHCP ou qui porte une passerelle** : elle reste dans la table de l'Enclave, et un Perimeter ne peut pas la citer. Une plage de cette table ne peut pas être reprise par une interface qui a la sienne.
5. **Adressage qui casserait un Perimeter** : refusé (`409 conflict`). Il faut d'abord changer le Perimeter.

Les points 4 et 5 remplacent la proposition du 2026-12-31 sur le retour d'une interface dans la FIB de l'Enclave. Les 128 tables sont posées à la création d'`edge`.

**À démontrer** : tunnels négociés par IKE, nomades, débit avec un grand nombre de règles, matériel réel.
