# Modèle objet : Enclave, Perimeter, Binding, Tunnel

## 1. Enclave [DÉCIDÉ]

- Implémentation : **VNET jail**. Pile réseau indépendante : interfaces, routes, ARP, pf (règles, états, tables), sysctl réseau.
- Une interface physique, un VLAN ou un epair est **déplacé** dans l'Enclave (`ifconfig vlan100 vnet <jail>`) et disparaît de l'hôte.
- Inter-Enclave : uniquement par **epair filtrés** (équivalent inter-vDom links), donc explicite.
- Par Enclave : instances BIRD2 / strongSwan / HAProxy propres, limites `rctl`, datasets ZFS dédiés, délégation d'administration (RBAC API).
- Enclaves par défaut [DÉCIDÉ, ADR-0025] : `system` (ID 0, l'hôte, aucune interface), `mgmt` (ID 1, administration), `edge` (ID 2, WAN), non supprimables. Autres Enclaves [PROPOSÉ] : `ops`, `tenant-<nom>`, `svc-<nom>`.
- Alternatives de nom écartées : Realm, Bastion (connoté accès admin), Domain (trop proche de vDom).
- API indicative : `POST /enclaves`, attribution d'interfaces, de politiques, de modules.

## 2. Perimeter [DÉCIDÉ]

Portée intra-Enclave regroupant :
- interfaces / VLAN de rattachement,
- préfixes (CIDR sources et cibles, objets réseau),
- une **FIB dédiée**,
- NAT / BINAT, règles de filtrage,
- services liés (tunnels via binding, sessions BGP).

Mécanismes FreeBSD :
- `ifconfig vlan20 fib 3` : le trafic entrant sur l'interface utilise la FIB 3 (rattachement) ;
- `pf … rtable 3` : routage sélectionné par règle (PBR, passage explicite entre portées) ;
- BIRD2 : un protocole `kernel` par table + `pipe` filtrés entre tables (route leaking contrôlé, à la manière des route-targets MPLS) ;
- `setfib 3 <service>` : démon lié à une portée.

Contrainte : `net.fibs` est fixé au boot → **pool de FIB alloué par l'API**, jamais à la main [PROPOSÉ].

Nom : « Perimeter » retenu. Rejetés : « Area » (confusion OSPF), « Space » (trop vague). Alternative citée : « Sector ».

Cas d'usage identifiés :
1. défaut de routage par portée (utilisateurs via WAN1, backup via WAN2) ;
2. chevauchement d'adresses entre sites clients, résolu par BINAT à l'entrée du Perimeter ;
3. routes d'un tunnel partenaire visibles uniquement dans le Perimeter qui le consomme ;
4. chemin d'administration/supervision isolé de la production ;
5. transit contrôlé DMZ ↔ LAN par préfixes explicitement exportés.

### Perimeter `default` [DÉCIDÉ]

- Créé automatiquement dans chaque Enclave ; **non supprimable** ; nom et existence **read-only** ; politiques modifiables ; **deny-all** à la création.
- **Socle permanent de chaque tunnel** (REMPLACE l'idée antérieure « le tunnel sort de `default` dès son premier binding ») :
  - une SA à TS **0.0.0.0/0** permanente ;
  - **seul flux autorisé** : ICMP echo-request vers la **sonde `203.0.113.254/32`** (rate-limité), portée par une loopback par Enclave, surchargeable si la plage est déjà utilisée ou filtrée ;
  - tout le reste est **rejeté et journalisé** ;
  - plan de contrôle naturel : la session BGP/BFD peut vivre dans la SA de `default` (/31 de transit).
- Pairs refusant le 0/0 (Azure `UsePolicyBasedTrafficSelectors`, certains Cisco ASA) : TS de `default` **dégradé automatiquement** en `<IP/préfixe sonde du pair>/32 ↔ 203.0.113.254/32` [PROPOSÉ].

## 3. Modèle par intention [HYPOTHÈSE de travail, validée dans son principe]

Le Perimeter déclare **qui est en face** (`remote_prefixes`), **ce qu'on expose et sous quelle identité** (`exposures`, `binat` optionnel) et **les politiques**. L'API en déduit les CHILD_SA, les TS (TS locaux = adresses **post-NAT**, vues par le pair), les règles pf, les routes, et les contrôles d'audit (cohérence TS ↔ NAT ↔ règles).

### Exemple (cas OPNsense du porteur : une destination sans BINAT, le reste avec BINAT)

```yaml
enclave: agences
perimeter: partenaire-x
  tunnels:
    - name: ipsec-partenaire-x
      mode: dedicated
  remote_prefixes: [10.199.0.0/16]
  exposures:
    - local: 192.168.10.10/32        # exposé tel quel
    - local: 172.16.50.0/24          # réseau réel
      binat: 10.184.202.0/24         # identité vue par le pair
  policies:
    - from: remote  to: exposures  services: [https]  action: pass
```

Exemple tel qu'échangé ; avec le modèle binding (§4), le mode se porte sur le binding et non sur le Perimeter.

Génération :
- `dedicated` : **2 CHILD_SA** — (10.199.0.0/16 ↔ 192.168.10.10/32) et (10.199.0.0/16 ↔ 10.184.202.0/24) — BINAT pf sur l'interface locale du Perimeter ([ADR-0044](../decisions/ADR-0044-pf-if-ipsec-nat.md)) ;
- `shared` : la SA 0/0 de `default` ; BINAT et filtrage par pf ; tag rattachant le trafic au Perimeter ;
- dans les deux cas : routes dans la FIB du Perimeter, règles pf, contrôles d'audit.

Gain vs OPNsense : plus de combinaison manuelle Phase 2 / NAT / règles (première source d'erreurs) ; bascule `shared` ↔ `dedicated` sans réécriture.

## 4. Binding (Tunnel × Perimeter) [PROPOSÉ, utilisé comme hypothèse de travail]

- Relation **N:N** : plusieurs tunnels vers un Perimeter (population multi-agences, tunnels redondants) ; un tunnel vers plusieurs Perimeters (entités distinctes sur un même lien).
- Le **mode est porté par le binding** (question posée au moment du rattachement — DÉCIDÉ par le porteur).
- Modes [DÉCIDÉ] :
  - **`shared`** (défaut) : SA partagée, hérite du 0/0 de `default`, pf classe par CIDR source/destination, **le Perimeter le plus spécifique gagne**, `default` ne reçoit que le résiduel ;
  - **`dedicated`** : ajoute une CHILD_SA (if_ipsec/reqid), **ne remplace jamais `default`** ; séparation cryptographique (clés, compteurs, supervision par Perimeter).
  - Les deux modes sont sûrs ; seul le niveau de séparation change (filtrage vs cryptographie). Noms rejetés : `strict` (laisse croire que `shared` est laxiste), `passthrough` (= bypass strongSwan / IPsec passthrough NAT), `transparent` (= firewall bridge L2) ; variante citée non retenue : `filtered` / `negotiated`.
- API indicative : `POST /enclaves/{id}/perimeters/{id}/tunnels` `{"tunnel": "agence-lyon", "mode": "shared"}`.

### Garde-fous de l'API [PROPOSÉ]

- **Pas de recouvrement ambigu** : sur un même tunnel, deux bindings se distinguent par des `remote_prefixes` disjoints ou des `exposures` disjointes ; sinon refus.
- ~~Au plus un binding `shared` par tunnel~~ : abandonné le 2026-12-30 (ADR-0006), plusieurs sont admis si les adresses vues par le pair sont disjointes ; il peut coexister avec des bindings `dedicated` (politique la plus spécifique choisie par le noyau ; priorités explicites, vérifiées par l'audit).
- Priorité de classement documentée et auditée : Perimeter le plus spécifique, puis `default`.
- **Suppression d'un Perimeter** refusée tant que des bindings existent, sauf `on_delete: rebind_default` (explicite, audité). DÉCIDÉ (porteur) : un tunnel orphelin « revient » à `default` — dans le modèle final il n'en sort jamais, il perd simplement ses bindings.
- Validation du mode contre le **peer profile** du tunnel (voir [ipsec-interop.md](ipsec-interop.md)).
- `require_mode: dedicated` sur un Perimeter [PROPOSÉ] : refuse les tunnels ne supportant pas `dedicated` (cloud) — exigence de sécurité assumée et tracée.

## 5. Parenté [DÉCIDÉ]

- **Enclave → Tunnels + sessions BGP/BFD** (transport).
- **Enclave → Perimeters** : identification, autorisation, NAT, portée des routes.
- **Binding** relie les deux.

> « Le tunnel porte la session, le Perimeter porte les routes, le binding fait le lien. »

## 6. Offre type

1 Enclave « Agences » portant les tunnels IKE de raccordement des agences + n Perimeters identifiant les populations (CIDR), chacune rattachée par binding `shared` ou `dedicated`.
