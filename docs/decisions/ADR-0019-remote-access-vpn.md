# ADR-0019 — VPN d'accès distant : IKEv2, pas de VPN SSL

- **Statut** : pas de VPN SSL **DÉCIDÉ** ; IKEv2/TCP avec 2FA = orientation porteur ; chaîne d'authentification **PROPOSÉ**
- **Liens** : [security-model.md §5](../architecture/security-model.md)

## Orientation
- VPN SSL jugé obsolète : non intégré.
- IKEv2 sur TCP (RFC 8229) ; authentification interactive 2FA supportant TOTP et clés physiques.
- WireGuard : inadapté à l'accès utilisateur (paire de clés seule, pas de MFA interactive) ; pertinent en site-à-site.

## Proposé
- strongSwan, authentification multiple **RFC 4739** : certificat machine/utilisateur puis EAP utilisateur dans le même échange.
- TOTP : **EAP-RADIUS** (EAP-GTC/TTLS) vers **privacyIDEA** (ou FreeRADIUS).
- Clé physique : **PIV/smartcard** (YubiKey, Nitrokey ; PKCS#11) portant le certificat ; FIDO2/WebAuthn absent d'IKE.
- Cible : certificat sur clé matérielle **+** TOTP via EAP, ou l'un des deux selon le profil. PKI via OpenBAO.

## Risques [OUVERT]
RFC 8229 non supporté par les clients natifs Windows/Android, variable macOS/iOS → client à fournir/recommander (strongSwan app, NCP…). Support RFC 8229 dans strongSwan récent à vérifier.
