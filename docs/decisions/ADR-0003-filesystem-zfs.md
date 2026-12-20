# ADR-0003 — Système de fichiers : ZFS

- **Statut** : **DÉCIDÉ** (2026-12-20, porteur, A10)

## Décision
**ZFS** plutôt qu'UFS :
- **boot environments** : mises à jour atomiques avec rollback (image immuable sur FreeBSD) ;
- datasets à propriétés imposées (`readonly`, `exec=off`, `setuid=off` sur /var, /tmp…) ;
- chiffrement natif, checksums d'intégrité (arguments BP-028 niveau E) ;
- snapshots supports des versions de configuration (ADR-0017) et dataset dédié pour la KEK (ADR-0015).

UFS ne se défend que pour une appliance très contrainte en RAM, hors cible.
