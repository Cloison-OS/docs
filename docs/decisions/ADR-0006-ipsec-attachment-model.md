# ADR-0006 — Rattachement IPsec : binding, modes shared/dedicated, Perimeter default

- **Statut** : voir tableau
- **Liens** : [object-model.md](../architecture/object-model.md), ADR-0007, ADR-0008

| Élément | Statut |
|---|---|
| Mode demandé au moment du rattachement d'un tunnel à un Perimeter | DÉCIDÉ |
| Modes `shared` (SA partagée, routage par tag, défaut) / `dedicated` (SA dédiée, séparation cryptographique) | DÉCIDÉ |
| Noms `strict`, `passthrough`, `transparent` | REJETÉ |
| Relation N:N tunnel ↔ Perimeter via objet **binding** portant le mode | PROPOSÉ (utilisé comme hypothèse) |
| Tunnels **ne quittent jamais** `default` ; `default` = SA 0/0 permanente, seul ICMP echo vers `203.0.113.254/32`, reste rejeté + journalisé | DÉCIDÉ (porteur) |
| `shared` hérite du 0/0, classement pf par CIDR, Perimeter le plus spécifique gagne | DÉCIDÉ |
| `dedicated` ajoute une CHILD_SA sans remplacer `default` | DÉCIDÉ |
| Tunnels non rattachés → `default` ; tunnels orphelins → `default` | DÉCIDÉ |
| Suppression d'un Perimeter avec bindings refusée sauf `on_delete: rebind_default` (audité) | PROPOSÉ |
| Refus des recouvrements ambigus ; ≤ 1 binding `shared` par tunnel | PROPOSÉ |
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
