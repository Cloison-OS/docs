# ADR-0017 — Sauvegarde, versions de configuration, rollback, console fermée

- **Statut** : exigences **DÉCIDÉ** (porteur) ; cibles de sauvegarde et accès à la console fermée **DÉCIDÉ** (2026-12-20, A12, A13) ; reste de la mise en œuvre **PROPOSÉ**
- **Liens** : [security-model.md §3](../architecture/security-model.md)

## Exigences (DÉCIDÉ)
- Backup natif avec panel de protocoles fiables (porteur : S3, SFTP, FTPS, « git-like »).
- **n dernières configurations** sur l'appliance.
- Depuis la console CSP (Scaleway, OVH noVNC, série, KVM), **revenir au boot** à une configuration antérieure.
- Console CSP = **console fermée** : paramétrage minimal, rescue.

## Proposé
- Versions de config signées (numéro, horodatage, auteur, hash) + snapshots ZFS ; BEs pour l'OS ; rétention n avec minimum imposé.
- Cibles [DÉCIDÉ 2026-12-20, A12] : **S3 + Object Lock** par défaut (configuration signée et secrets chiffrés) ; **export Git de la configuration signée, sans secrets, en HTTPS**. Git/SSH et SFTP retirés : l'image n'a plus de client SSH (ADR-0029). **FTPS exclu**.
- Flux config (signée, sans secrets) et secrets (chiffrés `age` pour clé publique client hors ligne) séparés.
- Console TUI sans shell : état, IP de management, choix de version, BE précédent, diagnostic, remise usine + restauration ; authentification obligatoire (le CSP a aussi accès à la console) : compte local + TOTP ou code de secours (ADR-0029). [DÉCIDÉ 2026-12-20, B27] Même menu sans shell en Flex et en Locked ; le shell `doas` limité n'existe qu'en Flex.
- Rollback ne ressuscite jamais identités révoquées ; rollbacks journalisés et alertés.
