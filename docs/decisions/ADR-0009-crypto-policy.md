# ADR-0009 — Politique cryptographique : ANSSI uniquement, sans dégradation

- **Statut** : DÉCIDÉ (2026-12-11) ; profil TLS et authentification IKEv2 par signature **DÉCIDÉ** (2026-12-21, porteur) ; suites et durées IKE et ESP **DÉCIDÉ** (2026-12-31, porteur), à vérifier avant de les figer dans le code

## Décision
- CloisonOS **ne propose pas et ne compile pas** de protocoles dont la survie, la sécurité ou le durcissement posent problème : **IKEv1**, DES/3DES, MD5, SHA-1, groupes DH < 2048, etc.
- Uniquement des suites **solides et validées ANSSI**. **Aucune dégradation** : un pair qui n'accepte pas une suite conforme ne monte pas ; l'API le **refuse à la déclaration**.
- S'applique à **Flex comme à Locked** (socle commun non négociable).
- **Précision (2026-12-21)** : SHA-1 est exclu comme **algorithme négociable** (signature, intégrité, PRF, empreintes de certificats). IKEv2 l'impose dans la détection de NAT (`NAT_DETECTION_*_IP`, RFC 7296), qu'on ne peut pas retirer sans casser le protocole : c'est le seul usage toléré, interne au protocole, jamais proposé ni négocié (ADR-0019).

## Conséquences
- strongSwan compilé sans IKEv1 ni algorithmes faibles ; même logique pour OpenSSL, OpenSSH et la chaîne.
- La liste des « jamais compilés » devient un **livrable de conformité**.
- Remplace la formulation antérieure « meilleure suite acceptée par le pair, écart documenté ».
- GW Azure policy-based (IKEv1) hors périmètre. Cohérent avec le rejet de FTPS (ADR-0017, proposé).

## Profil TLS (DÉCIDÉ 2026-12-21)
S'applique à tout service TLS de CloisonOS. Il est en place dans l'API (`cloison-apid`, cloisonos#19). Les autres composants (NTS-KE, DoT) s'y alignent par la recompilation durcie (build#20).

| | Admis | Refusé |
|---|---|---|
| Version | TLS 1.3 | TLS 1.2 et antérieures |
| Suites | `TLS_AES_256_GCM_SHA384`, `TLS_AES_128_GCM_SHA256` | `TLS_CHACHA20_POLY1305_SHA256`, `TLS_AES_128_CCM_SHA256`, `TLS_AES_128_CCM_8_SHA256` |
| Échange de clés | `X25519MLKEM768` (hybride post-quantique, en premier), P-384, P-256 | X25519 seul, P-521, X448, groupes FFDHE |
| Certificats | ECDSA P-384, signature SHA-384 | RSA, SHA-1 |

- **Par compilation, pas par configuration** : en Go, les suites TLS 1.3 ne sont pas réglables (`crypto/tls`). La restriction vient du module cryptographique **FIPS 140-3** de Go, inscrit dans le binaire (`godebug fips140=on` dans `go.mod`). Le démon **refuse de démarrer** si ce module a été désactivé au lancement (`GODEBUG`).
- **Mesuré sur le banc** (2026-12-21, OpenSSL 3.5, `cloison-apid`) : sans le module FIPS, ChaCha20-Poly1305 et X25519 seul étaient acceptés ; avec lui, ils sont refusés. Les autres lignes du tableau ont été vérifiées une à une.
- **Écarté** : réduire à AES-256-GCM seul. Il faudrait modifier `crypto/tls` et maintenir cette modification à chaque version de Go.

## Authentification IKEv2 par signature (DÉCIDÉ 2026-12-21)
- **RFC 7427 obligatoire** : méthode d'authentification 14 (« Digital Signature »), avec une empreinte SHA-2 de 256 bits ou plus, négociée par la notification `SIGNATURE_HASH_ALGORITHMS`.
- **Méthode 1 refusée** (« RSA Digital Signature » de la RFC 7296). Elle impose SHA-1 : un pair qui ne sait signer qu'ainsi **ne monte pas**, et CloisonOS ne signe jamais lui-même en méthode 1. C'est l'application du principe « aucune dégradation », sans exception, Flex comme Locked.
- **Conséquence : FortiClient VPN gratuit (7.4.3) n'est pas pris en charge.** Il ne sait signer qu'en méthode 1, constaté sur le banc et confirmé par le porteur (Cloison-OS/lab#2). Un client nomade doit gérer la RFC 7427 (ADR-0019).
- La seule présence tolérée de SHA-1 reste la détection de NAT, interne au protocole (précision ci-dessus).

## Chaînes de certificats externes (DÉCIDÉ 2026-12-31, porteur, A56)
- **Portée** : certificats des autorités externes des nomades et des postes qu'elles signent ([ADR-0026](ADR-0026-secret-generation-mini-pki.md)). La mini-PKI reste en ECDSA P-384.
- **Admis** : ECDSA P-256 ou P-384, ou RSA de 3072 bits au moins ; signatures SHA-256 au moins. Motif : les PKI d'entreprise sont souvent en RSA.
- **Refusés** : RSA de moins de 3072 bits, SHA-1. La méthode 1 d'IKEv2 reste refusée : une clé RSA signe selon la RFC 7427.
- **À vérifier avant de figer la liste dans le code** : guides de l'ANSSI.

## Suites IKE et ESP (DÉCIDÉ 2026-12-31, porteur, A54)
| | IKE | ESP | Emploi |
|---|---|---|---|
| **S1** | `aes256gcm16-prfsha384-ecp384` | `aes256gcm16-ecp384` | par défaut, sites et nomades |
| **S2** | `aes256-sha384-ecp384` | celle de S1 | tunnel de sites dont le pair ne gère pas GCM en IKE, sur choix explicite |

- **Durées** : IKE 2 h 30, ESP 50 min.
- **Une seule suite proposée par tunnel** : le pair ne peut pas en choisir une autre. S2 remplace S1, elle ne s'y ajoute pas.
- **Motif** : d'après leur documentation, AWS, Azure (sauf la référence Basic), Google, Scaleway et OVHcloud acceptent S1 ; Scaleway ne précise pas la PRF. P-384 est déjà le choix du projet pour TLS et la PKI.
- **À vérifier avant de figer ces valeurs dans le code** : conformité point par point aux guides de l'ANSSI, et montage de tunnels réels avec les clouds. Ni l'une ni l'autre n'est faite à ce jour.
- S1 n'est le réglage d'origine d'aucun de ces clouds : l'interface doit afficher les réglages à reporter chez le pair.
