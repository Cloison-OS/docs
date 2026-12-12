# AGENTS.md — CloisonOS

Instructions pour tout agent de développement ou de rédaction (outil-agnostique). En cas d'écart, les ADR de [docs/decisions/](docs/decisions/README.md) font foi.

## Projet

CloisonOS : distribution routeur/firewall dérivée de FreeBSD, durcie (SecNumCloud, ANSSI BP-028 niveau E), API First, déployée as-code. Phase de conception, pas encore de code.

## Avant d'agir

1. Lire `docs/decisions/README.md` (statuts), `docs/open-questions.md`, `docs/glossary.md`.
2. Ne jamais contredire une décision **DÉCIDÉ** ; ne jamais présenter une proposition **PROPOSÉ** comme acquise.
3. Vérifier toute information externe (versions, offres cloud, support de protocoles) : les notes datent du 2026-12-11.

## Invariants (DÉCIDÉ)

- Base FreeBSD ; pas de NixOS.
- Crypto ANSSI uniquement, sans dégradation ; IKEv1 et algorithmes faibles ni proposés ni compilés (Flex comme Locked).
- Pas de VPN SSL.
- Aucun interpréteur (python, perl, ruby, node, tcl) dans l'image appliance.
- Enclave = VNET jail ; Perimeter obligatoire ; `default` auto, non supprimable ; les tunnels ne quittent jamais `default` (SA 0/0, seule la sonde ICMP `203.0.113.254/32` autorisée).
- Modes de binding : `shared` (défaut) et `dedicated`.
- Aucun secret dans cloud-init ; cache local scellé obligatoire ; `cloison-secretd` cible.
- Pas de break-glass en Locked ; recours = rebuild à la dernière bonne configuration connue.
- TOTP natif sur tous les comptes de gestion ou d'accès.
- CLI `cloison` ; démons `cloison-*`.

## Conventions

- Langue : français ; identifiants techniques en anglais.
- Statuts : DÉCIDÉ, PROPOSÉ, HYPOTHÈSE, REJETÉ, REMPLACÉ, OUVERT (définitions ci-dessous).
- Toute modification de décision : nouvel ADR ou section « Révision » datée, mise à jour de l'index et des questions ouvertes.
- Les configurations sont décrites par **intention** (YAML déclaratif) ; l'API dérive les mécanismes.

## Structure

```
README.md            vision, plan du corpus
AGENTS.md            ce fichier
docs/glossary.md
docs/architecture/   overview, object-model, routing, ipsec-interop, security-model
docs/decisions/      ADR-0001 … ADR-0023 + index
docs/open-questions.md
docs/backlog.md
docs/history/        journal chronologique de la conception
```
