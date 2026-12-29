# ADR-0010 — Deux flavors de release : Flex et Locked

- **Statut** : DÉCIDÉ (principe et noms) ; modalités **DÉCIDÉ** (2026-12-20, porteur, A9)

## Décision
- **CloisonOS Flex** : durcissement **par configuration** ; quelques durcissements compilés s'ils sont des bonnes pratiques minimales sans raison de contournement, ou non réalisables par configuration.
- **CloisonOS Locked** : durcissement **compilé** ; seule une marge de configuration raisonnable reste ouverte.
- Noms initiaux « développement » / « production » remplacés par Flex / Locked (« développement » suggérait instable). Alternative citée : `standard` / `hardened`.

## Modalités (DÉCIDÉ 2026-12-20)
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
| Shell admin | `doas` limité, journalisé, depuis la console (DÉCIDÉ 2026-12-20) | aucun : root verrouillé, pas de su/sudo/doas (DÉCIDÉ 2026-12-20) |
| Break-glass | console fermée (compte local + TOTP), plus le shell `doas` | aucun accès root (DÉCIDÉ) ; la console fermée reste ouverte au compte local + TOTP, menu sans shell (DÉCIDÉ 2026-12-20, B27) |
| Jetons API statiques | autorisés avec expiration (PROPOSÉ) | interdits |
| SSH | **aucun**, ni livré ni activable (DÉCIDÉ 2026-12-13, ADR-0029, remplace ADR-0027) | **aucun** (DÉCIDÉ 2026-12-13, ADR-0029) |
| Noyau | `GENERIC` d'origine | allégé, compilé par le projet (DÉCIDÉ 2026-12-29, ADR-0011) |
| Patchset CloisonOS (durcissements HBSD) | — | après la première version (DÉCIDÉ 2026-12-29, ADR-0011) |
