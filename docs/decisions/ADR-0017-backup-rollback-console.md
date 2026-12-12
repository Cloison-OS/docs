# ADR-0017 — Sauvegarde, versions de configuration, rollback, console fermée

- **Statut** : exigences **DÉCIDÉ** (porteur) ; mise en œuvre **PROPOSÉ**
- **Liens** : [security-model.md §3](../architecture/security-model.md)

## Exigences (DÉCIDÉ)
- Backup natif avec panel de protocoles fiables (porteur : S3, SFTP, FTPS, « git-like »).
- **n dernières configurations** sur l'appliance.
- Depuis la console CSP (Scaleway, OVH noVNC, série, KVM), **revenir au boot** à une configuration antérieure.
- Console CSP = **console fermée** : paramétrage minimal, rescue.

## Proposé
- Versions de config signées (numéro, horodatage, auteur, hash) + snapshots ZFS ; BEs pour l'OS ; rétention n avec minimum imposé.
- Cibles : **S3 + Object Lock** (défaut), **Git/SSH**, **SFTP** ; **FTPS exclu** (à confirmer par le porteur).
- Flux config (signée, sans secrets) et secrets (chiffrés `age` pour clé publique client hors ligne) séparés.
- Console TUI sans shell : état, IP de management, choix de version, BE précédent, diagnostic, remise usine + restauration ; authentification obligatoire (le CSP a aussi accès à la console).
- Rollback ne ressuscite jamais identités révoquées ; rollbacks journalisés et alertés.
