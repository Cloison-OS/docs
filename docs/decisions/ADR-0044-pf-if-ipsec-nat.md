# ADR-0044 — `pf` et NAT avec `if_ipsec` : réglages imposés et lieu de la traduction

- **Statut** : traduction sur l'interface locale du Perimeter **DÉCIDÉ** (2026-12-30, porteur, A49) ; `filtertunnel` verrouillé dans le noyau et nomades sans interface par poste **DÉCIDÉ** (2026-12-30, porteur, A50) ; autres réglages imposés **PROPOSÉ** ; emplacement des nomades **DÉCIDÉ** (A51) ; états liés à l'interface du tunnel et contrôle de l'adresse des postes **DÉCIDÉ** (2026-12-31, porteur, A52), plage de `reqid` et politiques (A57)
- **Liens** : [ADR-0005](ADR-0005-perimeter.md) (Perimeter, FIB, BINAT), [ADR-0006](ADR-0006-ipsec-attachment-model.md) (binding, sonde), [ADR-0019](ADR-0019-remote-access-vpn.md) et [ADR-0034](ADR-0034-automatic-tunnel-firewall-rules.md) (nomades), [ADR-0043](ADR-0043-multipath-tunnel-active-passive.md) (chemins, bascule)

## Contexte
Le mode `shared` repose sur une SA unique en `0.0.0.0/0`, une interface `if_ipsec` par chemin, et `pf` pour le filtrage, le classement et le BINAT. Un ticket FreeBSD signale que le NAT de `pf` ne fonctionne pas sur ces interfaces. Il fallait le vérifier avant J4. Aucune version de CloisonOS ne contient encore de tunnel.

## Constats (banc du 2026-12-30, FreeBSD 15.2-RELEASE, noyau `GENERIC`)
Essais en IPv4 et en IPv6, avec des jails VNET, puis entre deux VM, avec des clés manuelles et avec strongSwan 6.2.0.

1. **NAT et BINAT fonctionnent** sur `if_ipsec` avec `filtertunnel=1` : 80 connexions TCP sur 80.
2. **Avec les réglages d'origine, `pf` ne voit pas une partie du trafic entrant** du tunnel : IPv6 en transit, IPv4 à options, et tout ce qui vise la passerelle elle-même. Une règle de blocage sur l'interface est alors sans effet, et le BINAT échoue en IPv6. Si une politique IPsec classique existe dans la même jail, l'IPv4 en transit est concerné aussi.
3. **Une jail VNET neuve ne reprend pas les réglages de l'hôte** : elle démarre avec les valeurs d'origine.
4. **Deux Perimeters de même plage locale se mélangent** s'ils sont traduits sur la même interface `if_ipsec`. L'état de `pf` ne contient pas la FIB : deux connexions aux mêmes adresses et ports ont le même état. Constaté dans les quatre configurations essayées.
5. **Une connexion survit au changement d'interface** avec des états flottants, pas avec des états liés à l'interface.

## Décision (DÉCIDÉ 2026-12-30, porteur)
**La traduction d'adresses se fait sur l'interface locale du Perimeter**, jamais sur l'interface du tunnel. `if_ipsec` ne porte que des adresses déjà traduites, donc distinctes d'un Perimeter à l'autre, et un changement de chemin ne touche pas la traduction.

Règles générées pour un Perimeter P1 (`172.16.50.0/24` présenté comme `10.184.201.0/24`) :

```
pass in  on <lan_P1> from 172.16.50.0/24 to 10.199.0.0/16   rtable 1 \
    nat-to 10.184.201.0/24 bitmask static-port keep state (if-bound)
pass out on <lan_P1> from 10.199.0.0/16  to 10.184.201.0/24 rtable 1 \
    rdr-to 172.16.50.0/24 bitmask keep state (if-bound)
pass on { ipsec1 ipsec2 } keep state (floating)
```

~~La dernière règle ne montre que le type d'état : le filtrage par Perimeter s'y ajoute. La route vers l'identité traduite existe dans la FIB 0 et dans celle du Perimeter.~~ États et route : **remplacés** le 2026-12-31, voir la révision. Tout ceci est généré : l'utilisateur ne déclare que ses `exposures`.

## Réglages imposés dans toute Enclave portant un tunnel (PROPOSÉ)

| Réglage | Raison |
|---|---|
| `net.inet.ipsec.filtertunnel=1`, `net.inet6.ipsec6.filtertunnel=1` | `pf` voit tout le trafic sorti du tunnel |
| `enc0` arrêtée, `net.enc.in.ipsec_filter_mask=0`, `net.enc.out.ipsec_filter_mask=0` | pas de second passage dans `pf` |
| strongSwan : `policies = no`, `reqid` fixe égal à celui de l'interface | pas de politique classique concurrente |
| `net.fibs` posé dans la jail | sinon les FIB des Perimeters n'existent pas |
| réassemblage actif dans `pf` | sinon l'UDP IPv4 fragmenté ne passe pas le BINAT |
| `bitmask` sur toute traduction de réseau à réseau | sinon l'adresse de l'hôte est perdue |
| interface sans adresse : `inet6 -ifdisabled`, et une adresse /32 posée avant les routes | sinon l'IPv6 entrant est jeté, et les erreurs ICMP IPv4 partent avec la source `0.0.0.0` |

**Ordre et contrôle** :
1. Les réglages sont posés à la création de l'Enclave, **avant** le chargement de toute SA. S'ils ne peuvent pas l'être, aucun tunnel ne monte.
2. L'audit relit en continu les valeurs de `filtertunnel` et de `enc0`. Un écart est une alerte critique, car il ouvre le filtrage sans message d'erreur.
3. La suite d'essais de l'image vérifie qu'une règle de blocage arrête bien le trafic venu du tunnel : transit et passerelle, IPv4 et IPv6.

## `filtertunnel` verrouillé dans le noyau (DÉCIDÉ 2026-12-30, porteur, A50)
`filtertunnel` doit toujours valoir 1. L'API ne l'expose pas, et le noyau empêche de le changer.

**Pourquoi le noyau** (sources de FreeBSD 15.2, `sys/netipsec/ipsec.c`) : la valeur d'origine est 0 dans chaque nouvelle jail VNET, l'utilisateur root d'une jail VNET peut l'écrire, et `securelevel` ne la protège pas. Un oubli à la création ou un démon compromis suffirait donc à ouvrir le filtrage.

| Édition | Verrou |
|---|---|
| **Locked** | compilé à 1 et en lecture seule, même pour root ; `if_enc` absent du noyau et des modules |
| **Flex** | posé à 1 à la création de l'Enclave, puis verrouillé par le module `mac_cloisonpf` ; module `if_enc` non livré |

**Contrôle** : la valeur est vérifiée avant de monter un tunnel. Si elle n'est pas à 1, aucun tunnel ne monte. Si elle change ensuite, le verrou a échoué : tunnels de l'Enclave coupés et alerte critique, aussitôt.

**Flex, livré le 2026-12-31** (build#50) : `mac_cloisonpf` pose la valeur 1 dans chaque pile réseau, celle de l'hôte comprise, et refuse tout changement. `if_enc` n'est plus livré : les réglages de `enc0` du tableau ci-dessus sont sans objet. À démontrer : le verrou de Locked, et des tunnels réels dans l'image.

## Paquet déchiffré et politique de sa SA (DÉCIDÉ 2026-12-31, porteur, A57)
`mac_cloisonpf` applique le contrôle de la RFC 4301 (5.2, étape 4) : en mode tunnel, un paquet déchiffré doit être couvert par une politique d'entrée qui porte le `reqid` de sa SA. Sinon, il est jeté et compté (`net.inet.ipsec.cloison_spcheck_dropped`, par Enclave).

| Règle | Détail |
|---|---|
| **`reqid` 8192 à 16383 réservés aux tunnels de sites** | une interface `if_ipsec` n'a pas de politique : la plage dit au noyau de ne pas en exiger. Aucun nomade n'en reçoit |
| **Politiques des nomades sans port ni protocole** (MVP) | le contrôle ne compare que les adresses ; pf filtre les ports et les protocoles |

`cloison-ipsecd` attribue les `reqid` et respecte cette plage.

## Nomades (DÉCIDÉ 2026-12-30, porteur, A50 et A51)
**Pas d'interface par poste** : ce serait ingérable. Deux emplacements sont possibles :

| Emplacement | Usage |
|---|---|
| **Enclave `nomad`**, avec sa propre interface et sa propre adresse publique | **recommandé** : les nomades et les tunnels de sites n'ont rien en commun |
| **`edge`**, avec les tunnels de sites | petites configurations, une seule adresse publique |

Le renvoi des nomades de `edge` vers `nomad` par un lien entre Enclaves est écarté ([ADR-0006](ADR-0006-ipsec-attachment-model.md)).

**Un tunnel nomade, un pool, un Perimeter** : pour distinguer plusieurs populations, on ajoute des tunnels. Le Perimeter reconnaît la population à la plage du pool.

**DÉCIDÉ** le 2026-12-31 (révision ci-dessous), d'abord proposé : plusieurs tunnels nomades partagent la même adresse et le même port, et le **certificat** du poste désigne le sien. L'appliance vérifie que l'adresse intérieure de chaque paquet est bien celle attribuée au poste.

## À démontrer
- Pairs réels (FortiGate, OPNsense), NAT-T, transport du tunnel sur IPv6.
- Débit, nombre de tunnels, tenue dans la durée.
- Traduction retenue avec plus de deux Perimeters, plusieurs interfaces par Perimeter, et changement de chemin en IPv6.
- Bascule entre nœuds avec synchronisation des états (ADR-0043).
- Noyau de CloisonOS : les essais ont été faits sur `GENERIC`.

## Écarté
- **Traduction sur `if_ipsec`** : mélange possible entre Perimeters de même plage. À défaut de la solution retenue, l'API aurait dû refuser ces Perimeters.
- **Une interface et une SA par Perimeter** (`dedicated`) comme seule réponse : impossible avec les VPN cloud, et les états liés à l'interface empêchent les connexions de survivre à un changement de chemin.
- **Une paire `epair` par Perimeter** : fonctionne, au prix de deux interfaces et d'un saut de plus.
- **Traduction sur `enc0`** : interface commune à tous les tunnels, donc plus de règle par tunnel.
- **`ipfw nat`** : un second pare-feu à générer et à auditer.
- **IPsec par politiques avec BINAT sur le WAN** : des paquets sont sortis en clair pendant l'essai.

## Sources
- FreeBSD, [ticket 248474, NAT sur `if_ipsec`](https://bugs.freebsd.org/bugzilla/show_bug.cgi?id=248474) (consulté le 2026-12-30)
- FreeBSD, [if_ipsec(4)](https://man.freebsd.org/cgi/man.cgi?query=if_ipsec&sektion=4) et [enc(4)](https://man.freebsd.org/cgi/man.cgi?query=enc&sektion=4)

## Révision du 2026-12-31 : états, FIB et nomades (DÉCIDÉ, porteur, A52)
Elle prime sur ce qui précède. Aucun de ces mécanismes n'est encore livré.

**Tunnels et Perimeters**
1. **États liés à l'interface** (`if-bound`) sur `ipsecN` aussi, à la place de `floating` : une connexion n'appartient qu'au tunnel par lequel elle est entrée. Contrepartie acceptée : elle ne survit pas à un changement d'interface, elle se rouvre.
2. **La route vers l'identité traduite n'existe que dans la FIB de l'interface LAN.** La FIB 0 n'a aucun chemin vers un Perimeter.
3. **Une FIB par interface LAN** ([ADR-0005](ADR-0005-perimeter.md)) ; la traduction reste sur cette interface.

**Nomades**
1. **Aucune interface par poste** : ils emploient des politiques IPsec classiques, dans `edge` comme dans `nomad`. Le réglage `policies = no` du tableau ne vaut donc que pour les tunnels de sites.
2. **Le noyau contrôle l'adresse du poste** : l'adresse intérieure de chaque paquet doit appartenir à la SA qui l'a déchiffré, sinon le paquet est jeté. Même contrôle dans `edge` et dans `nomad`, en IPv4 et en IPv6.
3. **Deux montages, tous deux dans le MVP** :

   | | A : nomades dans `edge` | B : nomades dans `nomad` |
   |---|---|---|
   | Usage | petites configurations, une seule adresse publique | **recommandé** |
   | Séparation d'avec les sites | règles et Perimeters | en plus : démon, clés, pile réseau et adresse publique distincts |
   | Développement | **en premier** | ensuite, sans changer le format du tunnel |

   L'Enclave est un attribut du tunnel : passer de A à B ne change ni son format ni celui du Perimeter.
4. **Aucun trafic nomade, même déchiffré, ne passe par un lien entre Enclaves** ([ADR-0006](ADR-0006-ipsec-attachment-model.md)).
5. **Choix du tunnel par le certificat** : règles dans l'[ADR-0019](ADR-0019-remote-access-vpn.md), révision du même jour.

**Mise en œuvre des nomades** (PROPOSÉ)
- Une FIB de retour par LAN joint par des nomades, avec les réseaux du LAN et la sortie vers Internet du trafic chiffré.
- Le trafic d'un pool ne sort jamais en clair : une politique de rejet couvre chaque pool, posée par l'hôte.
- Seul un paquet sorti d'un tunnel est admis avec une adresse de pool.

**À démontrer** : contrôle de l'adresse avec des Perimeters, deux Enclaves à la fois, choix par certificat avec les clients Windows.
