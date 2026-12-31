# ADR-0043 — Tunnel à plusieurs chemins et cluster actif/passif

- **Statut** : cluster **actif/passif** seul visé pour l'instant, pair en **routes statiques** par défaut **DÉCIDÉ** (2026-12-30, porteur, A48) ; modèle du tunnel à plusieurs chemins et règles de bascule **PROPOSÉ** ; arbitre à deux nœuds et bascule de la route côté Scaleway **OUVERT**
- **Liens** : [ADR-0005](ADR-0005-perimeter.md) (Perimeter), [ADR-0006](ADR-0006-ipsec-attachment-model.md) (binding, sonde), [ADR-0007](ADR-0007-routing-layering.md) (BGP et BFD), [ADR-0008](ADR-0008-peer-profiles-cloud-interop.md) (profils de pairs), [ADR-0021](ADR-0021-deployment-target-scaleway.md) (Scaleway multi-AZ)

## Contexte
Chez Scaleway, une Flexible IP est zonale : les nœuds d'un cluster réparti sur plusieurs AZ n'ont pas la même adresse publique. Le pair doit donc monter un tunnel vers chaque nœud.

Avec les pare-feu courants, ce montage demande deux tunnels en mode VTI, un groupe d'interfaces, une passerelle sur ce groupe et deux routes identiques de métriques différentes. Il fonctionne, mais ses réglages sont dispersés entre plusieurs couches, donc difficiles à auditer.

## Décision (DÉCIDÉ 2026-12-30, porteur)
1. **Actif/passif seulement** : un nœud porte tout le trafic, les autres attendent. L'actif/actif n'est pas visé pour l'instant ; le modèle ne doit pas le rendre impossible.
2. **Pair en routes statiques par défaut**, selon le fonctionnement décrit plus bas. BGP reste possible pour les pairs qui le demandent.

## Modèle (PROPOSÉ)
1. **Un seul objet tunnel par site distant**, quel que soit le nombre de nœuds. Il contient des **chemins** : un par couple (nœud local, adresse du pair).
2. **Les chemins sont générés** depuis la liste des nœuds du cluster. Ils n'ont pas de priorité entre nœuds : le nœud utilisé est toujours l'actif.
3. **Chaque chemin a sa propre SA IKE** et ses propres clés. Aucune clé de session n'est partagée entre nœuds.
4. **Le Perimeter remplace le groupe d'interfaces** : règles, NAT et `remote_prefixes` y sont déclarés une fois. Un seul binding suffit pour tous les chemins.
5. **Interfaces et routes sont déduites**, visibles en lecture seule. Une vue unique montre les chemins, leur état, la route installée et les règles.

Esquisse indicative :

```yaml
tunnel: agence-lyon
  peer: { profile: fortinet-fortigate-route, endpoints: [198.51.100.10] }
  local: cluster              # un chemin par nœud, généré

perimeter: agences
  remote_prefixes: [10.20.0.0/16]
  exposures: [{ local: 172.16.50.0/24 }]
  bindings: [{ tunnel: agence-lyon, mode: shared }]
```

## Pair en routes statiques, mode par défaut (points 1 et 2 DÉCIDÉ, à démontrer sur banc)
1. Les tunnels vers **tous** les nœuds restent montés.
2. **Seul le nœud actif répond à la sonde** `203.0.113.254`. Le pair la surveille dans chaque tunnel et retire la route du tunnel où elle se tait.
3. Le pair change ainsi de tunnel quelle que soit la cause de la bascule, y compris quand l'ancien nœud et son tunnel fonctionnent encore. Deux métriques fixes, sans cette surveillance, ne suffisent pas.
4. [PROPOSÉ] **Un nœud passif ne relaie aucun trafic**, même reçu par un tunnel monté : il le rejette et le journalise.

Conséquence pour l'ADR-0006 : dans un cluster, le silence de la sonde signifie « ce chemin n'est pas actif », et pas forcément « ce tunnel est en panne ». L'état du tunnel d'un nœud passif se lit dans l'API.

**Pair en BGP** [PROPOSÉ] : une session par chemin, et non plus par tunnel (ADR-0007). Le nœud passif annonce ses routes avec une préférence plus faible.

## Règles de bascule (PROPOSÉ)
1. **Le rôle appartient au cluster**, pas à un tunnel ni à un Perimeter : tout bascule ensemble.
2. **Pas de retour automatique** vers l'ancien nœud actif.
3. **Jamais deux nœuds actifs.** À trois nœuds, un sur chaque AZ, la majorité désigne l'actif. À deux nœuds, il faut un arbitre extérieur.
4. **Chaque nœud peut porter toute la charge.**
5. **Connexions en cours** : les états de `pf` sont synchronisés vers les nœuds passifs. Les connexions qui passent dans les tunnels devraient survivre à la bascule, ce qui reste à démontrer. Celles qui sortent avec l'adresse publique d'un nœud sont coupées, car cette adresse ne suit pas.

## Mise en œuvre
- **J4** : un seul nœud, un seul chemin accepté. Le format du tunnel prévoit la liste des chemins, pour l'étendre sans rompre l'API.
- **Cluster** : jalon ultérieur, à deux puis trois nœuds.

## Ouvert
1. **Arbitre à deux nœuds** : lequel, et que faire s'il est injoignable.
2. **Route du VPC** : une route personnalisée désigne une ressource comme prochain saut. La déplacer par l'API de Scaleway oblige l'appliance à détenir un droit sur le cloud, à limiter au strict nécessaire. Une adresse virtuelle dans le réseau privé l'éviterait, si Scaleway l'accepte entre AZ.
3. **Pairs qui ne savent pas surveiller une adresse** : le nœud passif pourrait ne pas monter son tunnel, au prix d'une bascule plus lente.

## À vérifier sur banc
- Retrait de la route par la surveillance de la sonde, et délai de bascule, sur FortiGate et OPNsense.
- ~~NAT et BINAT de `pf` sur `if_ipsec`~~ : vérifiés le 2026-12-30, avec des réglages à imposer ([ADR-0044](ADR-0044-pf-if-ipsec-nat.md)).
- Maintien des connexions lors d'une bascule, états synchronisés entre AZ.
- Adresse virtuelle entre AZ dans un réseau privé Scaleway, et délai de déplacement d'une route par l'API.

## Écarté
- **Un tunnel déclaré par nœud**, avec une préférence sur chaque binding (ADR-0007) : la même déclaration serait répétée pour chaque nœud, avec un risque d'écart entre elles.
- **Groupe d'interfaces et passerelle de groupe** exposés à l'utilisateur : ils font double emploi avec le Perimeter.
- **Actif/actif**, pour l'instant : le trafic de retour peut passer par un autre nœud que l'aller, ce qui demande des états synchronisés en continu entre AZ ou du NAT par nœud.

## Sources
- Scaleway, [routage dans un VPC](https://www.scaleway.com/en/docs/vpc/reference-content/understanding-routing/) (consulté le 2026-12-30)
- FreeBSD, [ticket 248474, NAT sur `if_ipsec`](https://bugs.freebsd.org/bugzilla/show_bug.cgi?id=248474) (consulté le 2026-12-30)

## Révision du 2026-12-30 : place des chemins et de BGP (DÉCIDÉ, porteur, A50)
1. **Les chemins sont générés et rendus dans `status.paths`.** `spec` ne les déclare pas : le passage en cluster ne change que `local`. Un réglage propre à un chemin pourra s'ajouter plus tard, en champ facultatif.
2. **BGP arrive juste après le MVP** ; le format du tunnel le prévoit dès J4. D'ici là, un pair qui n'accepte que BGP, comme [Scaleway Site-to-Site VPN](https://www.scaleway.com/en/docs/site-to-site-vpn/), n'est pas pris en charge.

## Révision du 2026-12-31 : effets du modèle des Perimeters (A52)
1. **Esquisse à lire autrement** (DÉCIDÉ, [ADR-0005](ADR-0005-perimeter.md)) : `remote_prefixes` se déclare sur le binding et `interface` sur chaque exposure. Un seul binding par tunnel suffit toujours pour tous les chemins.
2. **États liés à l'interface du tunnel** (DÉCIDÉ, [ADR-0044](ADR-0044-pf-if-ipsec-nat.md)) : sur un même nœud, une connexion ne survit pas à un changement de chemin, elle se rouvre. Le maintien des connexions lors d'une bascule entre nœuds (règles de bascule, point 5) reste à démontrer avec ce réglage.
