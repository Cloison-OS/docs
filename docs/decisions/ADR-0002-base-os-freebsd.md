# ADR-0002 — Base OS : FreeBSD (NixOS rejeté)

- **Statut** : DÉCIDÉ (2026-12-11)
- **Liens** : ADR-0011 (HardenedBSD), ADR-0012 (surface), ADR-0014 (cloison-init)

## Contexte
Hypothèse NixOS étudiée pour ajouter un caractère « déployé as-code » à l'« API First ».

## Analyse
- NixOS : déclaratif de bout en bout, builds reproductibles, générations atomiques, root read-only, durcissement compilé via overlays, SBOM/provenance, modules natifs ; BIRD2/HAProxy/CrowdSec/Coraza dans nixpkgs ; secrets via sops-nix/agenix.
- Pertes : pf → nftables ; pile BSD et jails → namespaces/systemd (surface plus large) ; licence GPL du noyau ; courbe d'apprentissage Nix.

## Décision
Rester sur **FreeBSD**. Objectif « as-code » atteint par une **image immuable construite as-code** (poudriere, base en lecture seule, configuration rendue depuis l'API), complétée par `cloison-init` (ADR-0014).

## Conséquences
Nous construisons nous-mêmes ce que Nix offre d'office (reproductibilité, rollback via ZFS BEs, inventaire).
