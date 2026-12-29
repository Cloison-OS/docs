# ADR-0037 — Filtrage d'interface par classes d'adresses (RFC), premier niveau de filtrage

- **Statut** : principes et macro-groupes **DÉCIDÉ** (2026-12-24, porteur) ; composition des groupes, cases par interface et alias partagés **DÉCIDÉ** (2026-12-29, porteur, A31), voir la révision du 2026-12-29 ; mécanismes pf détaillés **PROPOSÉ**
- **Liens** : [ADR-0025](ADR-0025-bootstrap-default-enclaves.md) (Enclaves `mgmt` et `edge`, adresses acceptées en mono-interface, B13), [ADR-0032](ADR-0032-admin-interface-services.md) (sources d'administration compilées), [ADR-0034](ADR-0034-automatic-tunnel-firewall-rules.md) (règles automatiques), [ADR-0035](ADR-0035-geoip-ip-reputation.md) (GéoIP et réputation, révision du 2026-12-24), [ADR-0006](ADR-0006-ipsec-attachment-model.md) (sonde `203.0.113.254/32`)

## Contexte
Lors de l'arbitrage des garde-fous GéoIP (A29, 2026-12-24), le porteur a rappelé qu'une interface doit pouvoir refuser, par exemple, le trafic des adresses privées, et inversement. pfSense et OPNsense le proposent sous la forme de deux cases (« Block private networks », « Block bogon networks »). CloisonOS en fait un mécanisme plus large et explicite, fondé sur les registres d'adresses à usage spécial (RFC 6890).

## Décision (DÉCIDÉ 2026-12-24, porteur)
1. **Filtrage par classes d'adresses sur chaque interface**, par source : autoriser ou refuser le trafic selon la RFC qui définit la plage.
2. **Premier niveau de filtrage**, évalué avant tout autre : avant les règles automatiques (ADR-0034), la GéoIP et la réputation (ADR-0035) et les règles saisies.
3. **Groupes de RFC**, activables ou désactivables par groupe, et RFC par RFC dans les paramètres avancés de l'interface.
4. **Macro-groupes accessibles directement sur l'interface**, sans passer par les paramètres avancés : « Private Networks », « Public Networks », « Bogon Networks », « Extended considered public addresses », « Extended considered private addresses » (intitulé confirmé le 2026-12-24).
5. **Distinction rapide entre interfaces LAN et WAN** : le choix des macro-groupes suffit à qualifier une interface.

## Composition des groupes (DÉCIDÉ 2026-12-29, porteur)
Comparée aux registres IANA des adresses à usage spécial le 2026-12-29.

| Macro-groupe | IPv4 | IPv6 |
|---|---|---|
| Private Networks | `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` (RFC 1918) ; lien local `169.254.0.0/16` (RFC 3927) | ULA `fc00::/7` (RFC 4193) ; lien local `fe80::/10` (RFC 4291) |
| Bogon Networks | `0.0.0.0/8` (RFC 1122), `127.0.0.0/8` (RFC 1122), `192.0.0.0/24` (RFC 6890), documentation `192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24` (RFC 5737), ancien relais 6to4 `192.88.99.0/24` (RFC 7526), multicast `224.0.0.0/4` en source (RFC 5771), `240.0.0.0/4` (RFC 1112), `255.255.255.255/32` (RFC 919) | `::/128`, `::1/128`, `::ffff:0:0/96` et multicast `ff00::/8` en source (RFC 4291), `100::/64` (RFC 6666), documentation `2001:db8::/32` (RFC 3849) et `3fff::/20` (RFC 9637) ; tout l'IPv6 hors de `2000::/3` absent des autres groupes |
| Extended considered public addresses | AS112 `192.31.196.0/24` (RFC 7535) et `192.175.48.0/24` (RFC 7534) | AS112 `2001:4:112::/48` (RFC 7535) et `2620:4f:8000::/48` (RFC 7534), 6to4 `2002::/16` (RFC 3056), Teredo `2001::/32` (RFC 4380), NAT64 `64:ff9b::/96` (RFC 6052) |
| Extended considered private addresses | espace partagé CGNAT `100.64.0.0/10` (RFC 6598), banc d'essai `198.18.0.0/15` (RFC 2544) | banc d'essai `2001:2::/48` (RFC 5180), NAT64 à usage local `64:ff9b:1::/48` (RFC 8215) |
| Public Networks | tout ce qui n'est dans aucun groupe ni aucun alias RFC | de même |

L'espace non attribué à l'intérieur de `2000::/3` et de l'IPv4 (« full bogons ») vient après le MVP, par paquet signé (ADR-0035).

## Défauts et mécanismes
Les défauts par rôle WAN ou LAN proposés le 2026-12-24 sont **abandonnés** : voir la révision du 2026-12-29. Restent valables :
1. **Interface d'administration** (`mgmt`) : alignée sur les plages compilées de B13 (ADR-0025, ADR-0032), qui ne sont pas paramétrables.
2. **Sonde** `203.0.113.254/32` (TEST-NET-3, ADR-0006) : elle ne passe que dans les tunnels, après déchiffrement. Le refus des bogons s'applique aux interfaces physiques et VLAN, pas à la couche déchiffrée.
3. **Sortie** : tout est refusé par défaut ; une adresse interne non traduite n'est jamais émise. L'adresse de l'interface elle-même, privée derrière une box ou un NAT, n'est pas concernée.
4. **Audit** : les classes actives de chaque interface sont visibles.

## Conséquences
- Le refus des plages privées dans les listes de réputation (ADR-0035, garde-fous 2) devient inutile : ce filtrage relève des interfaces.
- L'espace non attribué (« full bogons ») suit le même circuit que les listes GéoIP : paquet signé et versionné.
- Le modèle d'interface gagne les classes d'adresses, en vue simple (cases) ; le détail, RFC par RFC, se règle dans les alias (révision du 2026-12-29).

## Révision du 2026-12-29 : cases par interface et alias partagés (porteur)
DÉCIDÉ, pour le jalon J3 (cloisonos#39), sauf mention contraire. Les faits marqués « essayé » viennent d'une VM FreeBSD 15.2 jetable, le même jour.

### 1. Cases par interface
Une interface n'a pas de rôle LAN ou WAN : elle se définit par les classes de **sources** qu'elle refuse en entrée. Le choix se fait quand on associe l'interface à une Enclave, et se modifie ensuite sans redémarrage.

| Champ (facultatif) | Case de l'interface web | Défaut | Alias refusé |
|---|---|---|---|
| `block_public_networks` | Block Public Networks | `false` | `SYS_PUBLIC_DENY` |
| `block_public_networks_extended` | sous-case « étendues » | `false` | `SYS_PUBLIC_DENY_EXT` |
| `block_private_networks` | Block Private Networks | `false` | `SYS_PRIVATE_DENY` |
| `block_private_networks_extended` | sous-case « étendues » | `false` | `SYS_PRIVATE_DENY_EXT` |
| `block_bogon_networks` | Block Bogon Networks | `true` | `SYS_BOGON_DENY` |

- Décocher une case n'ouvre rien : pf refuse tout ce qu'aucune règle n'autorise.
- L'interface web coche la sous-case avec la case principale ; on peut ensuite la décocher. L'API n'établit aucun lien entre les deux champs.
- **Avertissements, sans blocage** : interface à adresse publique qui accepte les sources privées ; « Public » et « Private » cochées ensemble.
- **`mgmt`** : ces cases ne coupent pas l'administration et n'élargissent pas ses plages compilées.
- **Cocher une case à chaud** coupe aussi les connexions déjà ouvertes depuis les sources désormais refusées, sans toucher aux flux sortants ni à l'administration.

### 2. Ordre d'évaluation
1. **Règles indispensables** au fonctionnement de CloisonOS ou exigées par une norme : DHCP, découverte des voisins IPv6, administration, DNS, NTP et NTS.
2. **Classes d'adresses.**
3. **Tunnels** (ADR-0034), puis règles saisies.

Le « premier niveau de filtrage » de la décision du 2026-12-24 s'entend donc après les règles indispensables. Essayé : toutes cases cochées, celles-ci continuent de fonctionner, et une source refusée n'atteint aucune règle de filtrage de tunnel.

- Les cases ne bloquent pas les règles indispensables et n'y dérogent pas. Ces règles sont **toujours visibles**, en lecture seule, filtrage Ethernet compris, avec leur ordre, leur origine et leur raison d'être.
- Un tunnel reste soumis aux classes. Si un pair déclaré tombe dans une classe refusée par l'interface, l'API refuse la déclaration et l'explique.

### 3. Alias
Définis dans `system`. Chaîne : **case → `SYS_…_DENY` → groupes `NET_…` → alias `RFC_…`**.

| Alias | Contenu d'origine | Modifiable |
|---|---|---|
| `RFC_<n>` | plages d'une RFC | non : fixé par la version de CloisonOS |
| `NET_PRIVATE`, `NET_PRIVATE_EXT`, `NET_PUBLIC_EXT` | alias RFC du macro-groupe | oui |
| `NET_BOGON` | alias RFC du macro-groupe, plus des CIDR saisis directement | oui |
| `NET_PUBLIC` | calculé : tout ce qui n'est dans aucun groupe ni aucun alias RFC | non |
| `SYS_PUBLIC_DENY`, `SYS_PUBLIC_DENY_EXT`, `SYS_PRIVATE_DENY`, `SYS_PRIVATE_DENY_EXT`, `SYS_BOGON_DENY` | le groupe `NET_…` correspondant | oui |

- **Deux étages** : `NET_…` dit ce qu'est une classe, `SYS_…_DENY` ce qu'une case refuse. On règle la politique des interfaces sans changer une définition employée ailleurs.
- **Portée** : modifier un alias agit sur toutes les interfaces où la case est cochée. Le réglage propre à une interface reste la case.
- **RFC à cheval sur deux groupes** : la RFC 4291 donne `RFC_4291_LINK_LOCAL` (privé) et `RFC_4291_SPECIAL` (bogon).
- **Diffusion** : l'option `shared` rend un alias lisible dans les autres Enclaves, jamais modifiable depuis elles. Chaque Enclave ayant son propre pf, elle en reçoit une copie, groupes dépliés.
- **Garde-fous** : préfixes `RFC_`, `NET_` et `SYS_` et noms en majuscules réservés à la plateforme ; `0.0.0.0/0`, `::/0` et boucles entre groupes refusés ; chaque modification est auditée ; retour aux valeurs d'origine possible.

### 4. Mise en œuvre
- `cloison-enclave` charge alias et classes au démarrage, avant de monter les interfaces. `cloison-pfd` applique ensuite les modifications à chaud. Arrêter `cloison-pfd` ne retire donc aucune protection.
- Les classes sont dans le jeu de règles principal, et non dans une ancre par interface : pas d'identifiant numérique d'interface en J3.
- **Magasin de configuration avancé de J4 à J3** : alias et cases se règlent par la déclaration `cloison:`, l'API et la CLI. S'il est illisible au démarrage, les valeurs d'origine s'appliquent, avec une alerte.
- PROPOSÉ (essayé) : une table par interface et par classe, vide quand la case est décochée. Changer une case remplace le contenu de la table, sans recharger les règles.
- PROPOSÉ (essayé) : contrôle complet des règles, tables et ancres chaque minute, comparé à la dernière configuration appliquée.
