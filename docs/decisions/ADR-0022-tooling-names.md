# ADR-0022 — Nommage des outils

- **Statut** : DÉCIDÉ (2026-12-11) ; révisé le 2026-12-12 (voir ci-dessous)

- CLI : **`aegix`** (pas `aegixctl`), dans l'esprit `gh`, `tofu`, `bao`. Exemples : `aegix login`, `aegix enclave list`, `aegix config rollback`.
- Démons : préfixe **`aegix-`** : `aegix-init`, `aegix-secretd` (évite la confusion avec la CLI).

## Révision (2026-12-12) — DÉCIDÉ

Suite au changement de nom du produit ([ADR-0023](ADR-0023-branding-cloisonos.md)), les principes ci-dessus sont conservés et les noms deviennent :

- CLI : **`cloison`** (sans suffixe `ctl`). Exemples : `cloison login`, `cloison enclave list`, `cloison config rollback`.
- Démons : préfixe **`cloison-`** : `cloison-init`, `cloison-secretd`.
- Namespace d'extension cloud-init : **`cloison:`** (ADR-0014).

## Révision (2026-12-21) : composants recompilés — DÉCIDÉ (porteur)

- Tout composant **non standard**, c'est-à-dire écrit par nous ou recompilé avec notre durcissement, prend un nom **`cloison-*`**. On les repère ainsi d'un coup d'œil (inventaire, journaux, `ps`, audit) parmi les composants d'origine.
- Démons écrits par nous : `cloison-apid` (API), `cloison-authd` (vérification des identifiants), `cloison-snmpd` (SNMPv3, ADR-0032), `cloison-init`, `cloison-secretd`.
- Composants recompilés : ntpd-rs durci (build#20) devient **`cloison-ntpd`** ; strongSwan durci devient **`cloison-ikev2d`** (ADR-0019, build#22).
- Composant écrit par nous en Rust : **`cloison-ikev2-tcpd`**, encapsulation TCP d'IKEv2 et de l'ESP (ADR-0019, helpers#5). Le résolveur `local-unbound` recompilé suivra la même règle ; son nom reste à fixer.
- Tant qu'un composant n'est pas recompilé, il garde son nom d'origine (aujourd'hui : `ntpd-rs`, `local-unbound`).

