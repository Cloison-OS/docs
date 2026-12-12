# ADR-0013 — Langage de l'API et du control plane : Go

- **Statut** : PROPOSÉ (en attente)

## Contexte
Le porteur envisageait Caddy + Node.js (N-API vers Rust/C++) ou Go sur mesure.

## Proposition
- **Go** : binaire statique, sûr en mémoire, bien supporté sur FreeBSD, dépendances vendorisables ; Caddy est en Go → API en **module Caddy** (TLS, mTLS, ACME et API dans un binaire unique) ou service Go derrière Caddy ; même écosystème que CrowdSec, Coraza, `cloison-init`, `cloison-secretd`, go-webauthn.
- **Node.js rejeté** (par recommandation) : runtime lourd, supply chain npm, **JIT incompatible avec W^X strict** (rédhibitoire en Locked), et contraire à la règle « aucun interpréteur ».
- **Rust (ou C audité)** pour les **helpers privilégiés** minimaux (pf, ifconfig, jails par ioctl), séparés par privilèges (**Capsicum**).
