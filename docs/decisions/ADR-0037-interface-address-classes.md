# ADR-0037 — Filtrage d'interface par classes d'adresses (RFC), premier niveau de filtrage

- **Statut** : principes et macro-groupes **DÉCIDÉ** (2026-12-24, porteur) ; composition des groupes, défauts par rôle d'interface, mécanismes pf **PROPOSÉ** ; intitulé du cinquième macro-groupe **OUVERT**
- **Liens** : [ADR-0025](ADR-0025-bootstrap-default-enclaves.md) (Enclaves `mgmt` et `edge`, adresses acceptées en mono-interface, B13), [ADR-0032](ADR-0032-admin-interface-services.md) (sources d'administration compilées), [ADR-0034](ADR-0034-automatic-tunnel-firewall-rules.md) (règles automatiques), [ADR-0035](ADR-0035-geoip-ip-reputation.md) (GéoIP et réputation, révision du 2026-12-24), [ADR-0006](ADR-0006-ipsec-attachment-model.md) (sonde `203.0.113.254/32`)

## Contexte
Lors de l'arbitrage des garde-fous GéoIP (A29, 2026-12-24), le porteur a rappelé qu'une interface doit pouvoir refuser, par exemple, le trafic des adresses privées, et inversement. pfSense et OPNsense le proposent sous la forme de deux cases (« Block private networks », « Block bogon networks »). CloisonOS en fait un mécanisme plus large et explicite, fondé sur les registres d'adresses à usage spécial (RFC 6890).

## Décision (DÉCIDÉ 2026-12-24, porteur)
1. **Filtrage par classes d'adresses sur chaque interface**, par source : autoriser ou refuser le trafic selon la RFC qui définit la plage.
2. **Premier niveau de filtrage**, évalué avant tout autre : avant les règles automatiques (ADR-0034), la GéoIP et la réputation (ADR-0035) et les règles saisies.
3. **Groupes de RFC**, activables ou désactivables par groupe, et RFC par RFC dans les paramètres avancés de l'interface.
4. **Macro-groupes accessibles directement sur l'interface**, sans passer par les paramètres avancés : « Private Networks », « Public Networks », « Bogon Networks », « Extended considered public addresses », et un cinquième (OUVERT, ci-dessous).
5. **Distinction rapide entre interfaces LAN et WAN** : le choix des macro-groupes suffit à qualifier une interface.

## Composition des groupes (PROPOSÉ)
| Macro-groupe | IPv4 | IPv6 |
|---|---|---|
| Private Networks | `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` (RFC 1918) ; lien local `169.254.0.0/16` (RFC 3927) | ULA `fc00::/7` (RFC 4193) ; lien local `fe80::/10` (RFC 4291) |
| Bogon Networks | `0.0.0.0/8` (RFC 1122), `127.0.0.0/8` (RFC 1122), `192.0.0.0/24` (RFC 6890), documentation `192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24` (RFC 5737), multicast `224.0.0.0/4` en source (RFC 5771), `240.0.0.0/4` (RFC 1112), `255.255.255.255/32` (RFC 919) ; espace non attribué (liste distribuée en paquet, ADR-0035) | `::/128`, `::1/128` (RFC 4291), `::ffff:0:0/96` (RFC 4291), `100::/64` (RFC 6666), documentation `2001:db8::/32` (RFC 3849) et `3fff::/20` (RFC 9637), multicast `ff00::/8` en source ; espace non attribué (paquet) |
| Extended considered public addresses | AS112 `192.31.196.0/24`, `192.175.48.0/24` (RFC 7534) ; ancien relais 6to4 `192.88.99.0/24` (RFC 7526) | 6to4 `2002::/16` (RFC 3056), Teredo `2001::/32` (RFC 4380), NAT64 `64:ff9b::/96` (RFC 6052) et `64:ff9b:1::/48` (RFC 8215) |
| Cinquième groupe (intitulé OUVERT, proposé : « Extended considered private addresses ») | espace partagé CGNAT `100.64.0.0/10` (RFC 6598), banc d'essai `198.18.0.0/15` (RFC 2544) | — |
| Public Networks | tout le reste de l'espace unicast global | tout le reste de `2000::/3` |

Chaque ligne est un groupe de RFC ; chaque RFC est activable seule dans les paramètres avancés.

## Défauts et mécanismes (PROPOSÉ)
1. **Interface WAN** (Enclave `edge`) : refus en entrée des sources « Private Networks », « Bogon Networks » et du cinquième groupe ; « Public Networks » et « Extended considered public addresses » autorisés.
2. **Interface LAN** : refus en entrée des sources « Public Networks » (lutte contre l'usurpation, BCP 38) et « Bogon Networks » ; à adapter pour un LAN en adressage public.
3. **Interface d'administration** (`mgmt`) : alignée sur les plages compilées de B13 (ADR-0025, ADR-0032), qui ne sont pas paramétrables.
4. **Exceptions toujours présentes** : la découverte de voisins IPv6 (ICMPv6, lien local) et le DHCP restent possibles sur le lien quand l'interface en a besoin. La sonde `203.0.113.254/32` (TEST-NET-3, ADR-0006) ne passe que dans les tunnels, après déchiffrement : le refus des bogons s'applique aux interfaces physiques et VLAN, pas à la couche déchiffrée.
5. **pf** : une ancre par interface, évaluée en tête (`block in quick on <if> from <cls_…>`), avec une table par groupe, chargée par le helper privilégié qui applique déjà les règles automatiques ; règles en lecture seule, gérées par l'interface parente (ADR-0034 § 4).
6. **Sortie** : refus en sortie WAN de toute source privée ou bogon non traduite, pour ne jamais émettre une adresse interne vers Internet.
7. **Audit** : les macro-groupes actifs de chaque interface sont visibles ; une interface WAN qui accepte les sources privées est signalée.

## Conséquences
- Le refus des plages privées dans les listes de réputation (ADR-0035, garde-fous 2) devient inutile : ce filtrage relève des interfaces.
- L'espace non attribué (« full bogons ») suit le même circuit que les listes GéoIP : paquet signé et versionné.
- Le modèle d'interface gagne les classes d'adresses, en vue simple (macro-groupes) et avancée (RFC une par une).
