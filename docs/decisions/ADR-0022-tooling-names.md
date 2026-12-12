# ADR-0022 — Nommage des outils

- **Statut** : DÉCIDÉ (2026-12-11) ; révisé le 2026-12-12 (voir ci-dessous)

- CLI : **`aegix`** (pas `aegixctl`), dans l'esprit `gh`, `tofu`, `bao`. Exemples : `aegix login`, `aegix enclave list`, `aegix config rollback`.
- Démons : préfixe **`aegix-`** : `aegix-init`, `aegix-secretd` (évite la confusion avec la CLI).

## Révision (2026-12-12) — DÉCIDÉ

Suite au changement de nom du produit ([ADR-0023](ADR-0023-branding-cloisonos.md)), les principes ci-dessus sont conservés et les noms deviennent :

- CLI : **`cloison`** (sans suffixe `ctl`). Exemples : `cloison login`, `cloison enclave list`, `cloison config rollback`.
- Démons : préfixe **`cloison-`** : `cloison-init`, `cloison-secretd`.
- Namespace d'extension cloud-init : **`cloison:`** (ADR-0014).
