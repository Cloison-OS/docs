# ADR-0022 — Nommage des outils

- **Statut** : DÉCIDÉ (2026-12-11)

- CLI : **`aegix`** (pas `aegixctl`), dans l'esprit `gh`, `tofu`, `bao`. Exemples : `aegix login`, `aegix enclave list`, `aegix config rollback`.
- Démons : préfixe **`aegix-`** : `aegix-init`, `aegix-secretd` (évite la confusion avec la CLI).
