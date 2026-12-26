# ADR-0025 — Préparation de l'image Flex, Enclaves par défaut, sélection des interfaces

- **Statut** : Enclaves par défaut, mono-interface, sélecteurs d'interfaces et retrait de Python en fin de personnalisation **DÉCIDÉ** (2026-12-12, porteur) ; syntaxe des sélecteurs et chaîne de préparation **DÉCIDÉ** (2026-12-20, porteur, A21, A19)  ; IPv6 ULA et `100.64.0.0/10`, `byAddress`, `byOrder` multi-pilotes et métadonnées **DÉCIDÉ** (2026-12-20, B13–B16) ; placement de l'API et relais L4 **DÉCIDÉ** (2026-12-21, porteur, A20)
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
