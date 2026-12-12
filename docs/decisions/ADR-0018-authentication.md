# ADR-0018 — Authentification (web, console, API, CLI)

- **Statut** : voir tableau
- **Liens** : [security-model.md §4](../architecture/security-model.md)

| Élément | Statut |
|---|---|
| TOTP natif sur tous les comptes de gestion/accès, console comprise | DÉCIDÉ |
| Web : bloc SSO + « continue with your passkey » ; encart séparé comptes locaux + TOTP | DÉCIDÉ |
| Clés physiques : priorité basse sauf si simple | DÉCIDÉ (porteur) |
| WebAuthn (passkeys + clés physiques) via go-webauthn, exige FQDN (RP ID) | PROPOSÉ |
| Compte brise-glace initial : hash argon2id via cloud-init, sans TOTP, console uniquement, alerte + rotation forcée | PROPOSÉ (porteur demandait aussi usage web : déconseillé) |
| Console : brise-glace ou compte + TOTP ; passkey impossible ; phrases de passe | PROPOSÉ |
| API/CLI sans mot de passe : OIDC device flow ou local + TOTP → jetons courts 15–60 min | PROPOSÉ |
| Automatisation : mTLS courte durée (PKI OpenBAO) ou OIDC client credentials, scopés Enclave/rôle | PROPOSÉ |
| Jetons statiques Flex uniquement (et standalone sans PKI), expiration obligatoire | PROPOSÉ |
| Pas de SSH en Locked | PROPOSÉ |
