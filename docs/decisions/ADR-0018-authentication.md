# ADR-0018 — Authentification (web, console, API, CLI)

- **Statut** : voir tableau
- **Liens** : [security-model.md §4](../architecture/security-model.md)

| Élément | Statut |
|---|---|
| TOTP natif sur tous les comptes de gestion/accès, console comprise | DÉCIDÉ |
| Web : bloc SSO + « continue with your passkey » ; encart séparé comptes locaux + TOTP | DÉCIDÉ |
| Clés physiques : priorité basse sauf si simple | DÉCIDÉ (porteur) |
| WebAuthn (passkeys + clés physiques) via go-webauthn, exige FQDN (RP ID) | PROPOSÉ |
| Compte initial (brise-glace) **avec TOTP, console comprise** : aucune exception au TOTP | DÉCIDÉ (2026-12-12, remplace « sans TOTP ») |
| Compte initial : hash argon2id via cloud-init (indisponible tant que `cloison-init` n'est pas livré, flua étant retiré : B29), **console uniquement, jamais web**, alerte à chaque usage + rotation forcée ; il ouvre la console fermée (menu sans shell), Flex et Locked | DÉCIDÉ (2026-12-20, A13 ; B27) |
| Enrôlement TOTP du compte initial à la première connexion console, avant toute autre action ; graine affichée en base32 et en QR code texte ; jamais transmise par cloud-init | PROPOSÉ |
| Codes de secours à usage unique (générés, ADR-0026) en second facteur de repli du compte initial : perte du terminal TOTP, dérive d'horloge sans NTP ; chaque usage alerte et invalide le code | DÉCIDÉ (2026-12-13, ADR-0029 § 4) ; format insensible à la disposition du clavier PROPOSÉ |
| Console : compte + TOTP (compte initial compris) ; passkey impossible ; phrases de passe | PROPOSÉ |
| API/CLI sans mot de passe : OIDC device flow ou local + TOTP → jetons courts 15–60 min | PROPOSÉ |
| Automatisation : mTLS courte durée (PKI OpenBAO) ou OIDC client credentials, scopés Enclave/rôle | PROPOSÉ |
| Jetons statiques Flex uniquement (et standalone sans PKI), expiration obligatoire | PROPOSÉ |
| Pas de SSH en Locked | REMPLACÉ par ADR-0027 (2026-12-13), lui-même REMPLACÉ par ADR-0029 : **aucun SSH**, ni livré ni activable, Flex comme Locked (DÉCIDÉ 2026-12-13) |
| Voies d'administration : API (comptes locaux et fédérés) et console des fournisseurs/hyperviseurs (série, noVNC/KVM, Proxmox), **console réservée aux comptes locaux + TOTP** (brise-glace) | DÉCIDÉ (2026-12-13, ADR-0029) |

## Révision 2026-12-12
Le compte initial n'est plus exempté du TOTP (arbitrage porteur, ADR-0026 § 5) : le compte le plus puissant, qui peut lire les secrets du vault, ne peut pas être le moins protégé. La dérive d'horloge, que l'exemption couvrait, est reportée sur les codes de secours.
