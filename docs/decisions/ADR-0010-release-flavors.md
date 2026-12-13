# ADR-0010 — Deux flavors de release : Flex et Locked

- **Statut** : DÉCIDÉ (principe et noms) ; modalités PROPOSÉ

## Décision
- **CloisonOS Flex** : durcissement **par configuration** ; quelques durcissements compilés s'ils sont des bonnes pratiques minimales sans raison de contournement, ou non réalisables par configuration.
- **CloisonOS Locked** : durcissement **compilé** ; seule une marge de configuration raisonnable reste ouverte.
- Noms initiaux « développement » / « production » remplacés par Flex / Locked (« développement » suggérait instable). Alternative citée : `standard` / `hardened`.

## Modalités proposées
1. Un **seul arbre source**, deux flavors de build (`src.conf`, `make.conf`, options poudriere).
2. Socle crypto/protocoles commun non négociable (ADR-0009).
3. **CI sur les deux flavors** (mêmes tests fonctionnels et d'interop).
4. Flavor **visible partout** (API, bannière, audit, export de conformité) ; Flex ne peut jamais passer pour conforme BP-028 E.
5. Flex = **banc d'essai** : un durcissement éprouvé en configuration est **promu en compilé** dans Locked.

## Différences connues par flavor
| Sujet | Flex | Locked |
|---|---|---|
| `runcmd`/`bootcmd` dans `cloison-init` | acceptés | refusés (DÉCIDÉ) |
| Secrets | `secretd` + fallback fichier chiffré (PROPOSÉ) | `secretd` obligatoire, aucun secret sur disque |
| Shell admin | `doas` limité, journalisé (PROPOSÉ) | aucun : root verrouillé, pas de su/sudo/doas (PROPOSÉ) |
| Break-glass | — | aucun (DÉCIDÉ) |
| Jetons API statiques | autorisés avec expiration (PROPOSÉ) | interdits |
| SSH | non activé par défaut ; activable par le client, temporisé, `mgmt` seule, CLI + shell `doas` (DÉCIDÉ, ADR-0027) | non activé par défaut ; activable en CLI seul, sans shell (DÉCIDÉ, ADR-0027) |
| Patchset CloisonOS (durcissements HBSD) | — | appliqué (PROPOSÉ) |
