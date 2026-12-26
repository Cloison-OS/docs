# ADR-0013 — Langage de l'API et du control plane : Go

- **Statut** : **DÉCIDÉ** (2026-12-21, porteur, A1)
- **Liens** : [ADR-0025](ADR-0025-bootstrap-default-enclaves.md) § 5 (API dans `system`, relais L4 dans `mgmt`), [ADR-0016](ADR-0016-privilege-model.md) (privilèges), [ADR-0012](ADR-0012-attack-surface-reduction.md) (aucun interpréteur), [ADR-0018](ADR-0018-authentication.md) (authentification)

## Contexte
Le porteur envisageait Caddy + Node.js (N-API vers Rust/C++) ou Go sur mesure. La proposition initiale faisait de l'API un **module Caddy** (TLS, mTLS, ACME et API dans un binaire unique). Elle ne tient plus depuis que l'API est placée dans `system`, sans réseau, derrière un relais dans `mgmt` (A20, ADR-0025 § 5).

## Décision (DÉCIDÉ 2026-12-21)
- **API et control plane en Go** : binaire statique, sûr en mémoire, bien supporté sur FreeBSD, dépendances vendorisées. Même écosystème que `cloison-init`, `cloison-secretd`, CrowdSec, Coraza et go-webauthn. Capsicum est accessible depuis Go (`golang.org/x/sys/unix`).
- **L'API termine elle-même le TLS** (`crypto/tls`, TLS 1.3, ADR-0009), dans `system`, et vérifie elle-même les certificats clients mTLS (ADR-0025 § 5).
- **Relais de `mgmt` en Go**, minimal : transmission des octets vers le socket de l'API, sans état ni secret. Pas de Caddy.
- **Helpers privilégiés minimaux en C audité ou en Rust**, sous Capsicum : pf, ifconfig, jails par ioctl, et les helpers TOTP existants (`cloison-totp`, `pam_cloison_totp`). L'API délègue à ces helpers ce qui demande des privilèges ou des secrets. Elle ne réimplémente pas la vérification TOTP.
- **Node.js écarté** : runtime lourd, supply chain npm, **JIT incompatible avec W^X strict** (rédhibitoire en Locked), et contraire à la règle « aucun interpréteur ».

## Révision du 2026-12-26 : politique des dépendances Go (porteur)
1. **Bibliothèque standard d'abord** (DÉCIDÉ).
2. **Aucune politique générale d'admission** (DÉCIDÉ) : chaque dépendance, `golang.org/x` compris, est validée **au cas par cas** par le porteur, puis vendorisée dans le dépôt (`vendor/`). La CI tient une **liste explicite des modules admis** et refuse tout autre module. Critères : bibliothèque maintenue, minimale, sans code généré au runtime, licence compatible avec BSD-2-Clause.
3. **Modules admis** (2026-12-26) : `golang.org/x/crypto` (Argon2id du facteur opérateur, ADR-0015) et `golang.org/x/sys` (cloisonos#43) ; `go.yaml.in/yaml/v3` (analyse de `#cloud-config` par `cloison-init`, ADR-0014, cloisonos#44 ; MIT et Apache-2.0, sans dépendance).
4. `go.mod` déclare `go 1.26.0`, comme l'exige `golang.org/x/crypto` ; la CI fixe la version par `go-version`.

## Conséquences
- Le module Caddy disparaît de la vue d'architecture. Les certificats publics (ACME), utiles pour un FQDN et WebAuthn (A14), passent par l'API : la mini-PKI de l'appliance (ADR-0026) reste la source par défaut.
- Le squelette v0 (cloisonos#18) part sur cette base : API Go sur socket Unix, relais L4 Go, helpers C existants.
