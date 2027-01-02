# ADR-0025 — Préparation de l'image Flex, Enclaves par défaut, sélection des interfaces

- **Statut** : Enclaves par défaut, mono-interface, sélecteurs d'interfaces et retrait de Python en fin de personnalisation **DÉCIDÉ** (2026-12-12, porteur) ; syntaxe des sélecteurs et chaîne de préparation **DÉCIDÉ** (2026-12-20, porteur, A21, A19)  ; IPv6 ULA et `100.64.0.0/10`, `byAddress`, `byOrder` multi-pilotes et métadonnées **DÉCIDÉ** (2026-12-20, B13–B16) ; placement de l'API et relais L4 **DÉCIDÉ** (2026-12-21, porteur, A20) ; mise en œuvre des Enclaves par défaut **DÉCIDÉ** (2026-12-28, porteur, A46) ; pf d'une jail piloté par l'hôte seul **DÉCIDÉ** (2026-12-30, porteur) ; changement d'adresse des interfaces, Enclave `nomad` déclarée à l'initialisation, ressources des Enclaves et mémoire minimale **DÉCIDÉ** (2026-12-31, porteur)
- **Liens** : [ADR-0004](ADR-0004-isolation-enclaves.md) (Enclaves, conventions de nommage révisées), [ADR-0005](ADR-0005-perimeter.md) (Perimeter `default`), [ADR-0006](ADR-0006-ipsec-attachment-model.md) (tunnels dans `default`), [ADR-0010](ADR-0010-release-flavors.md) (Flex/Locked), [ADR-0012](ADR-0012-attack-surface-reduction.md) (aucun interpréteur), [ADR-0014](ADR-0014-cloison-init.md) (cloison-init), [ADR-0017](ADR-0017-backup-rollback-console.md) (console fermée)

## Contexte
Première étape concrète : produire une image **Flex** testable à partir d'une image FreeBSD officielle, puis fixer l'organisation réseau par défaut de toute appliance (Enclaves créées d'office, rattachement des interfaces). Les fournisseurs cloud ne permettent pas tous de connaître l'adresse MAC des interfaces au moment du build : le rattachement doit pouvoir s'appuyer sur d'autres critères.

## 1. Enclaves par défaut [DÉCIDÉ]

| ID | Nom | Nature | Interfaces | Rôle |
|---|---|---|---|---|
| 0 | `system` | l'hôte (`prison0`), pas une jail | **aucune** (seulement `lo0`) | console série / KVM / noVNC (console fermée, ADR-0017), ZFS et boot environments, `cloison-secretd`, pilotage des jails et du pool FIB |
| 1 | `mgmt` | VNET jail | seconde interface, mode admin/LAN | accès CLI, IHM et API |
| 2 | `edge` | VNET jail | première interface, mode WAN | trafic externe ; son Perimeter `default` porte les tunnels (ADR-0006) |

- Les trois Enclaves sont créées automatiquement et **ne sont jamais supprimables**, quel que soit le cas (y compris `edge` sans interface ni tunnel).
- Les ID sont **logiques et stables** ; ils ne correspondent pas aux JID attribués dynamiquement par FreeBSD (sauf 0, qui est toujours l'hôte).
- `system` n'émet ni ne reçoit aucun trafic réseau : toute interface physique, VLAN ou epair est déplacée dans une Enclave.
- Noms retenus pour éviter les collisions : `root` (utilisateur root, ADR-0016 ; système de fichiers racine), `console` (la console série/KVM relève de `system`), `default` (Perimeter `default` présent dans chaque Enclave).

## 2. Cas mono-interface [DÉCIDÉ]
Une instance n'ayant qu'une interface la rattache à **`mgmt`** ; `edge` existe sans interface.
- Client **DHCP accepté** sur cette interface.
- **Adresses RFC 1918 uniquement** (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`) : un bail ou une adresse statique hors de ces plages est **refusé** (adresse non configurée, événement journalisé et affiché sur la console fermée). L'administration n'est jamais exposée sur une adresse publique.
- [DÉCIDÉ 2026-12-20, B13] Sont aussi acceptées : IPv6 **ULA** (`fc00::/7`, plus le lien local `fe80::/10`) et l'espace partagé **`100.64.0.0/10`** (RFC 6598), utilisé par certains réseaux privés cloud. Aucune n'est routable sur Internet.

## 3. Sélection des interfaces [DÉCIDÉ ; syntaxe DÉCIDÉ 2026-12-20]
Le rattachement d'une interface à une Enclave est déclaré dans cloud-init (namespace `cloison:`), avec l'un des sélecteurs :

| Sélecteur | Valeur | Usage |
|---|---|---|
| `byMAC` | adresse MAC | MAC connue au build |
| `byOrder` | rang (0, 1, …) | MAC inconnue au build ; ordre stable chez le fournisseur |
| `byName` | nom FreeBSD (`vtnet1`, `ixl0`…) | matériel ou hyperviseur connu |
| `byAddress` | réseau en notation CIDR | interface identifiée par le sous-réseau qu'elle reçoit (DHCP ou métadonnées) |

Exemple :

```yaml
#cloud-config
cloison:
  enclaves:
    edge:
      interfaces:
        - byOrder: 0
    mgmt:
      interfaces:
        - byAddress: 172.16.0.0/12
```

Règles [DÉCIDÉ 2026-12-20] :
- Chaque sélecteur doit désigner **exactement une** interface ; zéro ou plusieurs correspondances, ou une interface revendiquée par deux Enclaves : **refus** au démarrage, appliance maintenue sur la console fermée avec le diagnostic (doctrine « refuser à la déclaration »).
- Sans déclaration : `byOrder`, rang 0 → `edge`, rang 1 → `mgmt` ; une seule interface → `mgmt` (§ 2).
- Correspondance avec nuageinit (`network.ethernets.<id>.match`) : `byMAC` ↔ `macaddress`, `byName` ↔ `name`, `byOrder` ↔ `driver` (pilote + numéro d'unité, motifs Lua). **`byAddress` n'a pas d'équivalent** : extension propre à `cloison-init`.
- `byOrder` suit l'ordre d'énumération du pilote (numéro d'unité : `vtnet0`, `vtnet1`…). [DÉCIDÉ 2026-12-20, B15] Si les interfaces candidates ont des pilotes différents, `byOrder` est **refusé** au démarrage (l'ordre entre pilotes n'est pas fiable d'un fournisseur à l'autre) ; le diagnostic demande `byMAC` ou `byName`.
- [DÉCIDÉ 2026-12-20, B14] Résolution de `byAddress` sans trafic dans `system` : découverte DHCP dans une jail VNET transitoire, puis déplacement de l'interface vers l'Enclave cible.

## 4. Chaîne de préparation [DÉCIDÉ 2026-12-20]
1. **Image de départ** : dernière RELEASE FreeBSD (15.2 au 2026-12-12), image `BASIC-CLOUDINIT` **ZFS** (`FreeBSD-15.2-RELEASE-amd64-BASIC-CLOUDINIT-zfs.qcow2.xz`). ZFS requis pour les boot environments (ADR-0003, ADR-0017).
2. **Initialisation** : cloud-init assuré par **nuageinit** (base FreeBSD, Lua via `flua`, sans Python), cohérent avec ADR-0012 et la cible `cloison-init`. **Vérifié le 2026-12-12** sur l'image 15.2 (banc QEMU) : `users` (avec `doas`/`sudo` par utilisateur), `ssh_authorized_keys`, `packages`, `package_update`, `write_files`, `runcmd`, `bootcmd`, `network`, `mounts`, `ntp`, `ca_certs`, `timezone`, `resolv_conf`, `power_state`, `phone_home`, `chpasswd`… Le disque est agrandi au premier boot ; la base est gérée par **pkgbase** (dépôt `FreeBSD-base`). **Pendant la préparation seulement** : nuageinit et `flua` sont retirés de l'image finale (DÉCIDÉ 2026-12-20, B7) ; jusqu'à `cloison-init`, l'image finale ne traite plus cloud-init (conséquence ouverte : B29).
3. **QEMU** : seed NoCloud (ISO étiquetée `cidata` : `user-data`, `meta-data`, `network-config`) ; port série sur un socket Unix pour s'y reconnecter ; console multiple (vidéo + série) ; deux `virtio-net` (rang 0 WAN, rang 1 admin).
4. **Ansible** [DÉCIDÉ, 2026-12-12] : playbook et rôles appliqués par SSH à la VM (rebranding, durcissement, intégrations cibles) pour produire l'image Flex testable.
   - Python n'est présent que **pendant la personnalisation** ; il est retiré **à la toute fin**, soit hors d'Ansible, soit par Ansible en mode shell sans Python (module `ansible.builtin.raw`).
   - Dernière étape, en mode `raw` : `pkg autoremove`, suppression des répertoires temporaires d'Ansible, puis **contrôle bloquant** de l'absence d'interpréteur (python, perl, ruby, node, tcl) dans les paquets et le système de fichiers ; échec = image rejetée.
   - Cible ultérieure : les mêmes rôles produisent des **artefacts** (overlay de fichiers, `src.conf`/`make.conf`, liste de paquets, options noyau) consommés par **poudriere**, pour une image reproductible construite sans interpréteur à aucun moment (nécessaire pour Locked, ADR-0010).

## 5. Placement de l'API [DÉCIDÉ 2026-12-21, A20]
L'API pilote jails, pf et FIB : elle s'exécute dans `system` mais **n'écoute que sur un socket Unix**, exposé dans `mgmt` par montage `nullfs`. Un relais dans `mgmt` le publie sur le réseau d'administration. Aucun port réseau ouvert dans `system`.

- **Le TLS se termine dans l'API**, dans `system`. Le relais de `mgmt` travaille au niveau 4 : il transmet les octets de la connexion vers le socket, sans les déchiffrer, sans état ni secret. La clé TLS et la vérification des certificats clients mTLS (ADR-0018) restent dans `system`. Un `mgmt` compromis ne peut ni lire le trafic d'administration ni usurper l'identité d'un client ; il peut seulement couper le service.
- Le relais transmet l'adresse du client par le **protocole PROXY** (v2). L'API s'en sert pour la limitation des essais et l'audit, jamais comme identité.
- Le relais est un binaire Go minimal (ADR-0013). Il écoute sur l'interface d'administration seulement.
- Les fichiers statiques de l'interface web sont servis par l'API, derrière le même TLS.
- [PROPOSÉ, mise en œuvre] Le socket de l'API est dans un répertoire qui lui est propre (`/var/run/cloison/api/`), seul monté dans `mgmt`. Le socket de `cloison-authd` (ADR-0018) reste dans `system`, hors de portée de `mgmt`.
- Certificat : mini-PKI de l'appliance par défaut (ADR-0026) ; certificat public (ACME) obtenu par l'API, en option, pour un FQDN (WebAuthn, A14).

## Conséquences
- Remplace la convention `enclave0`/`root` d'ADR-0004 (voir sa révision du 2026-12-12) ; `ops`, `tenant-<nom>`, `svc-<nom>` restent PROPOSÉ pour les Enclaves supplémentaires.
- `cloison-init` doit implémenter les quatre sélecteurs et le contrôle RFC 1918 du cas mono-interface.
- [DÉCIDÉ 2026-12-20, B16] Métadonnées : datasources **sans réseau en priorité** (NoCloud, config-drive) ; datasources HTTP des fournisseurs (ex. `169.254.42.42` chez Scaleway) lues depuis la jail qui porte l'interface concernée et transmises à `system` par socket. `system` n'a jamais de réseau.

## Révision du 2026-12-26 : routes par défaut par Enclave (porteur)
1. **Route par défaut propre à chaque Enclave** (DÉCIDÉ) : `mgmt` a sa route par défaut vers le réseau de management, par la passerelle de son interface ; les Enclaves autres que `system` et `mgmt` (`edge` et les suivantes) routent par `edge` ; `system` n'a aucune route, puisqu'il n'a pas de réseau.
2. **Étape intermédiaire** : tant que les Enclaves n'existent pas dans l'image, l'hôte porte le réseau et prend la route de `edge`, sinon celle de `mgmt`. `cloison-init` inscrit la passerelle de chaque Enclave dans l'attribution des interfaces, que le jalon Enclaves appliquera.

## Révision du 2026-12-28 : mise en œuvre des Enclaves par défaut (jalon J2)
DÉCIDÉ (A46, 2026-12-28, porteur). Les faits marqués « essayé » viennent d'une VM FreeBSD 15.2 jetable, le même jour.

1. **Création** : un outil lancé une fois au démarrage, dans `system`, avant le réseau. Il lit l'attribution écrite par `cloison-init`, crée les jails VNET `mgmt` et `edge` et y déplace les interfaces. Pas de démon root permanent : dans le MVP, changer une interface d'Enclave exige déjà un redémarrage. Si une Enclave ne se crée pas, l'administration reste fermée et la console affiche la cause.
2. **Racine des jails** : minimale, en lecture seule, construite avec l'image à partir d'une liste fermée de fichiers ; jamais la racine de l'hôte. Essayé : environ 19 Mo pour `mgmt`, 6 Mo pour `edge`.
3. **Lien `mgmt` → `edge`** : epair numéroté dans `192.0.0.0/29` (RFC 7335), plage réservée qui ne recouvre aucun réseau privé. `169.254.0.0/16` est exclu : FreeBSD ne relaie pas les adresses de lien local (essayé, RFC 3927). En IPv6 : plage ULA avec traduction d'adresse dans `edge`. [À vérifier : IPv6 sur le lien.]
4. **DHCP** : `dhclient` tourne dans l'Enclave de l'interface, seulement si elle est en DHCP. Il y garde des processus root ; dans `mgmt`, ce root dispose des privilèges horaires (ADR-0030). L'adresse statique est conseillée pour `mgmt`. L'accès à `bpf` n'est ouvert qu'aux Enclaves en DHCP.
5. **pf** : dès J2, un jeu minimal par jail, tout refusé par défaut, avec les seuls flux nécessaires (administration, lien, DHCP). La politique complète, les classes d'adresses et `cloison-pfd` restent en J3.
6. **DNS pour `system`** : `system` n'a plus de réseau. Un relais d'octets dans `mgmt`, par socket Unix, lui donne accès au résolveur local ([ADR-0031](ADR-0031-dns-upstream-dot-fdn.md)) : contrôle d'état en J2, résolution des pairs des tunnels en J4.
7. **Une seule interface** : `edge` n'a pas d'interface ; DNS et NTP de la plateforme sortent par la passerelle de `mgmt`, vers les mêmes destinations et les mêmes ports que par le lien, et rien d'autre. Sans cela, l'appliance n'aurait ni DNS ni heure sans serveur interne.
8. **Durcissement réseau** : les réglages `sysctl` du réseau ne sont pas hérités par les jails (essayé) ; ils sont posés dans chacune. Les modules du noyau nécessaires sont chargés au démarrage, avant `securelevel` 1.
9. **API et interface web** : J2 livre les routes `/enclaves` et `/interfaces` en lecture seule et la CLI ; les écrans viennent en J4c.

À l'arrêt d'une jail, son interface revient à l'hôte, désactivée et sans adresse, et la jail se recrée sans redémarrage à `securelevel` 1 (essayé). L'image doit garantir que l'hôte ne la réactive pas.

**Comportements validés à la réalisation** (cloisonos#38, DÉCIDÉ 2026-12-28, porteur) :
- **DHCP sans bail** : l'Enclave est en place, sans adresse ; ce n'est pas un échec, le bail peut arriver plus tard.
- **Adresse MAC différente** de celle relevée à l'initialisation (carte remplacée) : alerte seulement, sauf interface choisie par `byMAC` : refus. L'UUID suit le nom de l'interface.
- **Changement d'adresse de `mgmt`** : l'API, `cloison-secretd` et le relais redémarrent, pour que le certificat porte la bonne adresse. Brève coupure de l'API.
  - **Délai** : le changement est détecté par le relevé des Enclaves, lancé chaque minute ; le relais et le certificat suivent donc en une minute au plus environ, redémarrage compris. Pendant ce délai, l'administration par la nouvelle adresse peut ne pas répondre ou présenter l'ancien certificat. Un changement demandé par l'API est pris en compte aussitôt (révision du 2027-01-02).
- **Appliances initialisées avant J2 en adresse statique** : refusées, à réinitialiser ; leur attribution ne contient pas l'adressage.
- **IPv6 statique seulement** : SLAAC et DHCPv6 après le MVP (cloisonos#86).

**Racines des jails** (build#27, DÉCIDÉ 2026-12-28, porteur) :
- **Mise à jour** : les racines sont des copies des fichiers de paquets. Après chaque mise à jour de paquets, `cloison-enclave-roots build` les reconstruit et `cloison-enclave-roots check` signale un écart ; sinon, une jail garde d'anciennes versions, failles comprises. Commande manuelle en J2, à intégrer au mécanisme de mise à jour (build#46).
- **Pas de `schg`** dans les racines : il empêcherait de les reconstruire. Le montage en lecture seule les protège côté jail ; côté hôte, root peut les modifier.
- **VM de développement** : elle reste sans Enclaves, donc sans DNS ni NTP de la plateforme. Les Enclaves s'essaient sur l'image.

## Révision du 2026-12-30 : pf d'une jail piloté par l'hôte seul
DÉCIDÉ (2026-12-29 et 2026-12-30, porteur).

1. **Constat** : FreeBSD laisse root d'une jail VNET changer le pf de sa jail par netlink, même sans `/dev/pf` (essayé). Un attaquant root dans une Enclave pourrait donc lever son propre filtrage.
2. **Module noyau `mac_cloisonpf`** : dans une jail, il refuse le privilège pf à tout processus qui ne porte pas l'identité d'audit 64001. L'hôte la pose, avant l'entrée dans la jail, sur les seuls processus qui pilotent pf (`cloison-enclave`, `cloison-pfd`) ; la jail ne peut pas la poser, et ces processus ne sont pas traçables. Le module refuse seulement, n'accorde rien et ne se décharge pas.
3. **Sans le module, aucune Enclave** : l'administration reste fermée et la console affiche la cause.
4. **Noyau** : le module se compile avec les sources exactes du noyau de l'image, et se refait à chaque changement de noyau. Une modification du noyau lui-même est écartée tant que l'image garde `GENERIC` ([ADR-0011](ADR-0011-hardenedbsd.md)).
5. **`securelevel` des Enclaves** : égal à celui de l'hôte, au moins 1. Le noyau refuse de créer une jail à un niveau plus bas que celui de l'hôte : sans cette règle, une Enclave arrêtée ne se recréerait pas en Locked. À mettre en œuvre et à essayer.
6. **Conséquence pour l'administrateur** : `jexec <enclave> pfctl` est refusé ; le précéder de `setaudit -U -a 64001`.

**Étendu le 2026-12-31 à tout le réseau d'une Enclave** (DÉCIDÉ, porteur, A57 ; livré par build#50 et cloisonos#95) :
1. **Même règle pour les interfaces, les adresses, les routes, les voisins et les sysctl** d'une jail : l'hôte seul les change, sous l'identité d'audit 64001. `cloison-enclave` la pose sur `ifconfig`, `route`, `sysctl` et `dhclient`.
2. **Une seule identité** pour `dhclient` et pour le pilotage de pf, pour l'instant. `dhclient` sépare déjà sa partie exposée au réseau, et ne relit plus aucun bail enregistré.
3. **`lo0` est filtrée** comme les autres interfaces. Dans `mgmt`, seul le résolveur local y passe ; dans `edge`, rien. Un service qui passera par `lo0` aura sa propre règle.
4. **Dépannage** : `setaudit -U -a 64001 ifconfig -j <enclave> …`, de même pour `route -j` et `sysctl -j`. Les lectures n'ont besoin de rien.

## Révision du 2026-12-30 : Enclave `nomad` et chaîne des interfaces (porteur, A51)
1. **Enclave `nomad`** (DÉCIDÉ) : emplacement recommandé des terminaisons nomades ([ADR-0044](ADR-0044-pf-if-ipsec-nat.md)). Elle est facultative et a ses propres interfaces. Une adresse IP n'appartient qu'à une Enclave : son adresse publique demande donc une interface de plus.
2. **Interfaces au-dessus des Enclaves** (DÉCIDÉ dans son principe) : la section Interfaces de l'API et de l'interface web gère les interfaces physiques, puis les VLAN et l'agrégation de liens (LAGG). Une Enclave reçoit une ou plusieurs interfaces, de tout type. Le MVP se limite aux interfaces physiques.
3. **Mécanisme** (PROPOSÉ, non essayé) : LAGG et VLAN sont construits dans `system`, sans adresse ; seul le dernier maillon est attribué à une Enclave. Les VLAN d'un même LAGG peuvent ainsi aller dans des Enclaves différentes.
4. **Création de `nomad`** (DÉCIDÉ le 2026-12-31, révision suivante) : déclarée à l'initialisation. La création libre d'Enclaves reste après le MVP.

## Révision du 2026-12-31 : changement d'adresse des interfaces (DÉCIDÉ, porteur, A53)
L'adresse d'une interface, `mgmt` comprise, se change par l'API, la CLI et l'interface web. Champs, états et erreurs : [référentiel des routes, § 8 ter.2](../architecture/api-routes.md#8-ter2-adresses-des-interfaces). L'API enregistre la demande, sans privilège ; `cloison-enclave` la contrôle de nouveau et l'applique.

| | Sujet | Décision |
|---|---|---|
| I1 | Application | ~~par le contrôle de chaque minute ; immédiate quand `cloison-ipsecd` pourra la déclencher~~ en quelques secondes, puis contrôle de chaque minute (révision du 2027-01-02) |
| I2 | Interface de `mgmt` | à l'essai : sans confirmation par la nouvelle adresse en **5 minutes**, retour à l'adressage précédent |
| I3 | Changement de `mgmt` non confirmé, puis redémarrage | rejeté : l'appliance démarre avec le dernier adressage confirmé |
| I4 | Même réseau sur deux Enclaves | admis, avec un avertissement |
| I5 | DHCP et alias statiques ensemble | admis |
| I6 | MTU | non exposée ; à rouvrir si les tunnels l'exigent |
| I7 | Secours à la console | entrée « revenir à l'adressage d'initialisation », dans un lot à part |
| I8 | Retirer une adresse employée par un tunnel | refusé (`409`) |
| I9 | Plusieurs adresses sur l'interface de sortie d'`edge` | DNS et NTP de la plateforme sortent toujours par la première |

- **IPv4** : statique, DHCP ou les deux. **IPv6** : statique seulement, comme décidé le 2026-12-28.
- **Priorité** : l'API l'emporte sur la déclaration `cloison:`, lue à l'initialisation seulement.
- **Certificat, API et relais** suivent l'adresse de `mgmt` : ils redémarrent, les sessions ouvertes tombent.
- **Hors de ce lot** : changer une interface d'Enclave, routes statiques.

## Révision du 2026-12-31 : Enclave `nomad` (DÉCIDÉ, porteur, A52)
1. **Déclarée à l'initialisation dans le MVP** (`cloison:`). Sans déclaration, elle n'existe pas. Elle ne s'ajoute et ne se retire ensuite qu'en réinitialisant l'appliance. La création libre d'Enclaves vient après le MVP.
2. **Ses propres interfaces** : une vers Internet, avec sa propre adresse publique, une vers son LAN. Trois interfaces suffisent avec `mgmt` si `edge` reste vide ; cinq si `edge` porte aussi des sites et leur LAN.
3. **Sa propre route par défaut**, par son interface. Elle ne passe pas par `edge` : cela remplace pour elle la règle du 2026-12-26 (« les Enclaves autres que `system` et `mgmt` routent par `edge` »). Aucun lien ne la relie à une autre Enclave.
4. PROPOSÉ : identifiant 3, nom réservé `nomad`.

## Révision du 2026-12-31 : ressources des Enclaves et mémoire de l'appliance (DÉCIDÉ, porteur, A58)
L'hôte pose avec `rctl(8)` des plafonds à chaque Enclave, dès la création de sa jail, puis les relit (livré par cloisonos#96 et build#51). S'il ne peut pas les poser, l'Enclave ne démarre pas.

| Plafond | `edge` | `mgmt` |
|---|---|---|
| Mémoire résidente | 256 Mo | 1536 Mo |
| Mémoire réservée | 256 Mo | 1536 Mo |
| Processus | 128 | 256 |
| Descripteurs | 2048 | 4096 |

- **Mémoire minimale de l'appliance : 4 Go.** Les plafonds des deux Enclaves totalisent 1,8 Go ; 2 Go ne laissent pas de marge à l'hôte.
- **À revoir avec les tunnels** : valeurs d'`edge` à mesurer de nouveau, valeurs propres à `nomad` à fixer.

## Révision du 2027-01-02 : application immédiate de la configuration réseau (DÉCIDÉ, porteur, A61)
Demandé par A60. Mécanisme essayé en VM ; à éprouver dans une image construite.

1. **Un seul mécanisme** pour l'adressage, les alias, les cases et les Perimeters, suppressions comprises : ils tiennent dans un même fichier, que l'API remplace d'un bloc. Un processus de l'hôte surveille ce remplacement et lance le relevé que cron lance chaque minute.
2. **Le signal ne porte aucune donnée.** L'API n'a ni socket ni droit de plus. Le relevé refait tous les contrôles, comme avant.
3. **Délai** : adresse posée 1,3 s après l'enregistrement. L'outil attend une seconde, pour que la réponse de l'API parte avant que son adresse change. Une rafale donne au plus un relevé toutes les cinq secondes environ.
4. **Le relevé de chaque minute reste** : il applique seul si la surveillance est arrêtée, et annule un changement d'adresse de `mgmt` non confirmé.
5. **Un processus root permanent de plus** dans `system`, ce que la révision du 2026-12-28 évitait : il ne lit aucune donnée de l'API, n'écoute nulle part et ne reçoit que l'événement du noyau.
