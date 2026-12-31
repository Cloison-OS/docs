# ADR-0019 — VPN d'accès distant : IKEv2, pas de VPN SSL

- **Statut** : pas de VPN SSL **DÉCIDÉ** ; implémentation (strongSwan durci, `cloison-ikev2d`), transport TCP (RFC 9329) en processus Rust séparé, choix TCP ou UDP explicite **DÉCIDÉ** (2026-12-21, porteur) ; chaîne d'authentification des nomades et règles anti-Evil Twin **DÉCIDÉ** (2026-12-27, porteur) ; identité et population des nomades **DÉCIDÉ** (2026-12-31, porteur)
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
- **Exigences d'un client nomade** (DÉCIDÉ 2026-12-21) :
  - authentification par signature RFC 7427 en SHA-2 (ADR-0009) ;
  - IKEv2 sur TCP (RFC 9329) pour le transport TCP ;
  - mode configuration avec au moins l'adresse, le masque et le DNS.
- **FortiClient VPN gratuit (7.4.3) : non pris en charge.** Il gère l'IKEv2 sur TCP et demande un mode configuration complet, que strongSwan fournit (banc Cloison-OS/lab#2). Mais il ne sait signer qu'en méthode 1 (RSA avec SHA-1), refusée par l'ADR-0009. La prise en charge de la RFC 7427 par FortiClient sous licence (géré par EMS) reste à vérifier.
- Autres clients en TCP : l'application strongSwan ne le gère pas. Une prise en charge pourrait être financée auprès de l'équipe strongSwan.
- **Client Windows de CloisonOS** (DÉCIDÉ 2026-12-21, [ADR-0033](ADR-0033-windows-nomad-client.md)) : cœur strongSwan, ESP en espace utilisateur avec Wintun, interface légère, transport TCP par `cloison-ikev2-tcpd` en mode client ; authentification par certificat pour démarrer.

## Proposé
- Authentification multiple **RFC 4739** : certificat machine/utilisateur puis EAP utilisateur dans le même échange. Le client natif Windows ne la gère pas ; FortiClient est à vérifier.
- TOTP : ~~EAP-RADIUS vers privacyIDEA~~ → **remplacé** le 2026-12-27 : EAP-GTC vérifié par la pile PAM locale (révision ci-dessous).
- Clé physique : **PIV/smartcard** (YubiKey, Nitrokey ; PKCS#11) portant le certificat ; FIDO2/WebAuthn absent d'IKE.
- Cible : certificat sur clé matérielle **+** TOTP via EAP, ou l'un des deux selon le profil. PKI via OpenBAO.

## Risques
- **Clients** : aucun client identifié ne réunit aujourd'hui RFC 7427, RFC 9329 et mode configuration complet. FortiClient gratuit est exclu (méthode 1). Pistes : FortiClient sous licence, financement de la RFC 9329 dans l'application strongSwan.
- **TCP dans TCP** : débit dégradé sur un réseau avec pertes, contrepartie acceptée du mode TCP.
- **strongSwan** : 30 CVE en 2026 et un contributeur très majoritaire. Il faut une compilation minimale et une veille des correctifs.
- **Non testé sur le banc** : débit du relais, IPsec du noyau et `if_ipsec` dans les jails VNET.

## Travaux
- Cloison-OS/lab#2 : banc strongSwan (UDP) face à FortiClient 7.4.3, mode configuration et authentification.
- Cloison-OS/helpers#5 : `cloison-ikev2-tcpd` (Rust, RFC 9329).
- Cloison-OS/build#22 : `cloison-ikev2d`, strongSwan recompilé et durci (macro-tâche build#20).

## Révision du 2026-12-27 : authentification des nomades, anti-Evil Twin (porteur)
DÉCIDÉ (2026-12-27, porteur).

1. **Règles anti-Evil Twin** (fausse passerelle) :
   1. **racine et identité de la passerelle épinglées** dans le profil du nomade : la racine de l'appliance, l'intermédiaire « services » et l'identité attendue (nom ou adresse dans le certificat de la passerelle). Toute autre autorité est refusée, même publique ;
   2. **aucune clé partagée (PSK)** pour un tunnel nomade : la déclaration est refusée ; Étendu le 2026-12-27 (porteur) : **aucune PSK non plus pour un tunnel dont le pair distant est ANY** (`remote: ["*"]`), quel que soit son rôle (ADR-0034) ;
   3. **jamais d'EAP seul** (RFC 5998) : la passerelle s'authentifie toujours par certificat avant tout EAP, donc un second facteur ne part jamais vers un imposteur.
2. **Méthode cible** : **certificat à clé non exportable** (puce TPM du poste ou carte PIV), puis **TOTP en EAP-GTC**, dans le même échange (authentification multiple, RFC 4739). Le code est vérifié **localement par la pile PAM de l'appliance** (`pam_cloison_totp`, l'enrôlement de la console, ADR-0029), sans serveur externe.
3. **RADIUS non planifié** : il sert surtout en local, sur des équipements physiques, rarement dans le cloud. Une intégration RADIUS (Windows Server NPS, très utilisé en IKEv2/EAP, ou FreeRADIUS) reste une **cible future, à discuter avant validation**.
4. **Intégration modulaire pensée dès le départ** : la vérification du second facteur passe par une interface de **connecteurs**, comme pour la PKI et les coffres externes (ADR-0026 et ADR-0015, révisions du 2026-12-27). Le connecteur local (PAM) est le seul livré ; un connecteur RADIUS ou autre s'ajoutera sans recoder le socle (`cloison-ikev2d`, API, profils).
5. **Modules tiers (RADIUS, OIDC…) : autonomes** (DÉCIDÉ, 2026-12-27, porteur). Un module d'intégration tierce doit couvrir **à lui seul toutes les phases d'authentification au-delà du certificat**, soit le compte et le second facteur. Il ne se combine jamais avec le TOTP local, et chaque module est indépendant des autres. **Seul le module natif de CloisonOS** propose l'authentification et le TOTP par la pile PAM locale.
6. **Option à plus long terme**, non planifiée : certificat de courte durée émis après une connexion forte par un fournisseur d'identité (OIDC), résistant à l'hameçonnage.
7. **Calendrier** : MVP Flex au certificat seul ; second facteur dans un MVP « 2 », après validation des premières couches (ADR-0033, révision du même jour).

## Révision du 2026-12-31 : identité, population et emplacement des nomades (DÉCIDÉ, porteur, A52)
1. **Aucun format d'identité n'est imposé.** L'appliance ne peut ni garantir ni imposer la forme du nom (DN) d'un certificat : elle n'en déduit donc rien par défaut.
2. **L'autorité émettrice du certificat décide de la population** : chaque tunnel nomade dit à laquelle il fait confiance. Il y a **une autorité par population** (A55, [ADR-0026](ADR-0026-secret-generation-mini-pki.md)) : émettrice de la mini-PKI par défaut, ou externe au choix du client.
3. **Critères facultatifs**, en plus de l'autorité : une politique de certificat (OID), un motif de nom alternatif (SAN) ou de DN. Ils restreignent l'accès, ils ne remplacent jamais l'autorité.
4. **Un poste est désigné par l'émetteur et le numéro de série de son certificat**, dans les journaux comme dans la révocation. Le nom donné au client dans l'API est un libellé.
5. **Plusieurs tunnels nomades peuvent partager une adresse et un port** ; le certificat du poste désigne le sien. L'API **refuse deux tunnels indiscernables** : même adresse, même port, même autorité ou autorités qui se recouvrent, et aucun critère pour les départager.
6. **L'adresse intérieure de chaque paquet est contrôlée dans le noyau** : elle doit appartenir à l'association de sécurité (SA) qui l'a déchiffré, dans `edge` comme dans `nomad` ([ADR-0044](ADR-0044-pf-if-ipsec-nat.md)).
7. **`cloison-ikev2d` sans root** : après le MVP. Dans le MVP, il tourne dans la jail de son Enclave, jamais dans `system`.

**Autorité externe** : le cas visé est la PKI interne d'une entreprise (AD CS, par exemple), pleinement admise. L'administrateur charge les certificats de sa racine et de ses intermédiaires, qui n'ont pas à être reconnus par les navigateurs ; les postes gardent les certificats que leur DSI leur fournit. Seule la **clé privée** d'une autorité est refusée : l'appliance vérifie des certificats, elle n'en signe pas au nom du client.
