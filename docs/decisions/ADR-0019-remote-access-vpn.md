# ADR-0019 — VPN d'accès distant : IKEv2, pas de VPN SSL

- **Statut** : pas de VPN SSL **DÉCIDÉ** ; implémentation (strongSwan durci, `cloison-ikev2d`), transport TCP (RFC 9329) en processus Rust séparé, choix TCP ou UDP explicite **DÉCIDÉ** (2026-12-21, porteur) ; chaîne d'authentification **PROPOSÉ**
- **Liens** : [security-model.md §5](../architecture/security-model.md), [ADR-0009](ADR-0009-crypto-policy.md) (cryptographie), [ADR-0022](ADR-0022-tooling-names.md) (noms `cloison-*`), [étude comparative strongSwan / Libreswan](../history/2026-12-21-ikev2-strongswan-libreswan.md)

## Orientation
- VPN SSL jugé obsolète : non intégré.
- IKEv2 sur TCP, aujourd'hui **RFC 9329**, qui remplace le RFC 8229 : candidat sérieux pour remplacer le VPN SSL des nomades. Authentification interactive 2FA, avec TOTP et clés physiques.
- WireGuard : inadapté à l'accès utilisateur (paire de clés seule, pas de MFA interactive) ; pertinent en site-à-site.

## Décision (DÉCIDÉ 2026-12-21)
1. **strongSwan**, dernière version, **recompilé et durci**, renommé **`cloison-ikev2d`**.
   - IKEv2 seul, plugins minimaux, pilotage par VICI et secrets en mémoire.
   - Libreswan est écarté. Sur FreeBSD, son TCP repose sur un mécanisme du noyau Linux (`espintcp`) et ne fonctionne pas. Son port FreeBSD est ancien. Il ne gère ni l'authentification multiple RFC 4739, ni EAP-RADIUS, ni l'injection des secrets en mémoire.
   - Le mode configuration de strongSwan est complet : masque, DNS, domaines, sous-réseaux du tunnel partagé.
2. **Encapsulation TCP par un processus séparé, en Rust : `cloison-ikev2-tcpd`.**
   - Le noyau FreeBSD ne sait pas mettre l'ESP dans TCP. Le processus convertit le flux RFC 9329 en UDP local, une socket par session. Le chiffrement ESP reste dans le noyau, et le processus ne voit aucune clé.
   - Le processus est sans privilège et sous Capsicum. Rust, parce qu'il lit un flux venu d'Internet avant toute authentification, et pour une latence prévisible sur le chemin des données.
   - strongSwan reste presque intact, au plus un petit correctif pour garder l'adresse réelle du client dans ses journaux.
3. **TCP ou UDP : paramètre explicite de chaque terminaison**, sans repli d'un transport à l'autre ni mode hybride. En TCP, UDP 500 et 4500 sont fermés pour cette terminaison.

Base de la décision : [étude comparative du 2026-12-21](../history/2026-12-21-ikev2-strongswan-libreswan.md). Sources de première main : code de strongSwan, de Libreswan, du noyau FreeBSD et de la pile IKE d'Android.

## Clients
- Aucun client natif ne fait d'IKEv2 sur TCP. C'est vérifié pour Windows et Android ; pour macOS et iOS, rien n'a été trouvé, c'est à tester sur le banc.
- **FortiClient VPN 7.4.3** (version gratuite, Windows) gère l'IKEv2 sur TCP. Il fonctionne déjà face à Libreswan sous Linux, ce qui montre que son encapsulation suit la norme. Il exige le masque en mode configuration, ce que strongSwan sait envoyer.
- Le mode configuration et les méthodes d'authentification de FortiClient face à strongSwan sont à valider sur le banc (Cloison-OS/lab#2), ainsi que ses conditions d'usage face à une passerelle non Fortinet.
- Autres clients en TCP : l'application strongSwan ne le gère pas. Une prise en charge pourrait être financée auprès de l'équipe strongSwan.

## Proposé
- Authentification multiple **RFC 4739** : certificat machine/utilisateur puis EAP utilisateur dans le même échange. Le client natif Windows ne la gère pas ; FortiClient est à vérifier.
- TOTP : **EAP-RADIUS** (EAP-GTC/TTLS) vers **privacyIDEA** (ou FreeRADIUS).
- Clé physique : **PIV/smartcard** (YubiKey, Nitrokey ; PKCS#11) portant le certificat ; FIDO2/WebAuthn absent d'IKE.
- Cible : certificat sur clé matérielle **+** TOTP via EAP, ou l'un des deux selon le profil. PKI via OpenBAO.

## Risques
- **Clients** : dépendance à FortiClient pour les nomades en TCP, tant qu'aucun autre client ne gère le RFC 9329.
- **TCP dans TCP** : débit dégradé sur un réseau avec pertes, contrepartie acceptée du mode TCP.
- **strongSwan** : 30 CVE en 2026 et un contributeur très majoritaire. Il faut une compilation minimale et une veille des correctifs.
- **Non testé sur le banc** : débit du relais, IPsec du noyau et `if_ipsec` dans les jails VNET.

## Travaux
- Cloison-OS/lab#2 : banc strongSwan (UDP) face à FortiClient 7.4.3, mode configuration et authentification.
- Cloison-OS/helpers#5 : `cloison-ikev2-tcpd` (Rust, RFC 9329).
- Cloison-OS/build#22 : `cloison-ikev2d`, strongSwan recompilé et durci (macro-tâche build#20).
