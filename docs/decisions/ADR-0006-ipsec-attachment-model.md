# ADR-0006 — Rattachement IPsec : binding, modes shared/dedicated, Perimeter default

- **Statut** : voir tableau
- **Liens** : [object-model.md](../architecture/object-model.md), ADR-0007, ADR-0008

| Élément | Statut |
|---|---|
| Mode demandé au moment du rattachement d'un tunnel à un Perimeter | DÉCIDÉ |
| Modes `shared` (SA partagée, routage par tag, défaut) / `dedicated` (SA dédiée, séparation cryptographique) | DÉCIDÉ |
| Noms `strict`, `passthrough`, `transparent` | REJETÉ |
| Relation N:N tunnel ↔ Perimeter via objet **binding** portant le mode et, depuis le 2026-12-31, les réseaux distants | DÉCIDÉ (A51, A52) |
| Tunnels **ne quittent jamais** `default` ; `default` = SA 0/0 permanente, seul ICMP echo vers `203.0.113.254/32`, reste rejeté + journalisé | DÉCIDÉ (porteur) |
| `shared` hérite du 0/0, classement pf par CIDR, Perimeter le plus spécifique gagne | DÉCIDÉ |
| `dedicated` ajoute une CHILD_SA sans remplacer `default` | DÉCIDÉ |
| Tunnels non rattachés → `default` ; tunnels orphelins → `default` | DÉCIDÉ |
| Suppression d'un Perimeter avec bindings refusée sauf `on_delete: rebind_default` (audité) | REJETÉ (2026-12-30, A51) : suppression admise, avec aperçu et saisie du nom ([ADR-0005](ADR-0005-perimeter.md)) |
| Refus des recouvrements ambigus | DÉCIDÉ (A52) |
| ≤ 1 binding `shared` par tunnel | REJETÉ (A51) |
| Sonde sur loopback par Enclave, surchargeable ; TS de `default` dégradé pour pairs refusant 0/0 | PROPOSÉ |

## Historique (remplacement)
1. Proposition initiale : mode 1 (TS 0/0 + classement post-IKE par pf) / mode 2 (une CHILD_SA par Perimeter, if_ipsec/reqid). Attribut proposé alors : `ipsec_binding: shared | dedicated` sur le Perimeter.
2. Porteur : la question du mode est posée **au rattachement**. Noms : « passthrough »/« transparent » proposés puis écartés ; « strict » adopté puis **abandonné** par le porteur (« laisserait sous-entendre que le premier mode ne l'est pas ») → `shared` / `dedicated`.
3. Contre-proposition : binding N:N, `default` comme **repli exclusif** (le tunnel sort de `default` au premier binding). **REMPLACÉ** par (4).
4. Porteur : les tunnels **ne quittent jamais** `default`, qui devient un socle de contrôle verrouillé avec sonde. Position retenue.

## Justification de la sonde
Test de vie standard, scriptable côté pair et côté automatisation (OK/KO avant même tout Perimeter) ; plan de contrôle BGP/BFD naturel ; comportement uniforme et auditable. `203.0.113.254` ∈ TEST-NET-3 (RFC 5737) : non routé sur Internet, sans collision client.

## Points de vigilance
Pairs refusant 0/0 ; annonce BGP de la sonde et filtres bogons ; priorité de classement documentée et auditée.

## Révision du 2026-12-30 ([ADR-0043](ADR-0043-multipath-tunnel-active-passive.md))
[PROPOSÉ] Dans un cluster actif/passif, un tunnel contient un chemin par nœud et garde un seul binding par Perimeter.

[DÉCIDÉ, porteur] Quand le pair est en routes statiques, mode par défaut, seul le nœud actif répond à la sonde : son silence sur un chemin ne signifie pas forcément que le tunnel est en panne.

## Révision du 2026-12-30 : plusieurs Perimeters par tunnel, interface locale (DÉCIDÉ, porteur, A51)
1. **La relation N:N entre tunnels et Perimeters est confirmée.** Plusieurs bindings `shared` sur un même tunnel sont admis si les adresses vues par le pair sont disjointes. La limite d'un seul binding `shared` par tunnel est abandonnée. Ces Perimeters partagent les clés du tunnel ; `pf` et les FIB les séparent.
2. **Un lien entre Enclaves n'est jamais l'interface locale d'un tunnel**, et aucun tunnel n'y passe : ces topologies iraient contre l'isolation des Enclaves. L'API refuse ce choix et ne le propose pas.

## Révision du 2026-12-31 : contenu du binding, liens entre Enclaves (DÉCIDÉ, porteur, A52)
1. **Le binding porte les réseaux distants** (`remote_prefixes`), en plus du mode ([ADR-0005](ADR-0005-perimeter.md)). Un Perimeter a de 1 à 8 bindings.
2. **Plusieurs Perimeters sur un même tunnel** : la condition du 2026-12-30 (adresses vues par le pair disjointes) devient : **deux Perimeters n'ont jamais le même couple** (réseau distant, identité vue par le pair). Deux populations de réseaux distants disjoints peuvent donc venir par un même tunnel et joindre la même identité.
3. **Conséquence pour le classement** : deux Perimeters ne peuvent plus revendiquer le même paquet. La règle « le Perimeter le plus spécifique gagne » n'a plus à départager dans le MVP ; `default` garde le reste.
4. **Un tunnel nomade a un seul Perimeter**, et ce Perimeter n'a pas d'autre binding.
5. **Aucun trafic de tunnel ne passe par un lien entre Enclaves, chiffré ou déchiffré**, nomades compris. Un lien n'est donc ni l'interface locale d'un tunnel, ni l'interface d'une exposure : l'API refuse les deux.
6. **Suppression d'un tunnel** encore cité par un Perimeter : refusée. Le binding se retire d'abord.
7. **Aucun tunnel dans `mgmt` ni `system`** (A54) : `mgmt` ne sert que l'administration ([ADR-0032](ADR-0032-admin-interface-services.md)), `system` n'a pas d'interface.
