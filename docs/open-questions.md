# Questions ouvertes et propositions en attente

Chaque point appelle un arbitrage du porteur. Recommandation indiquée.

## A. Propositions en attente de validation

| # | Sujet | Recommandation | ADR |
|---|---|---|---|
| A1 | API en Go (module Caddy) + helpers Rust/C Capsicum, Node.js écarté | **Validé** le 2026-12-21 : Go, sans module Caddy (incompatible avec A20) ; relais L4 en Go | 0013 |
| A2 | HardenedBSD inspiration seulement ; FreeBSD + poudriere + patchset minimal | Valider | 0011 |
| A3 | Schéma de clés : AEAD, KEK par appliance, pepper HKDF, unseal par pair par défaut | **Validé** le 2026-12-26 : AES-256-GCM, KEK par appliance, pepper fixe, second facteur obligatoire en cluster | 0015 |
| A4 | Standalone : vTPM > KEK uid secretd + securelevel ≥ 2 > unseal opérateur | **Validé** le 2026-12-26 et étendu : données chiffrées (ZFS natif) avec la KEK, déverrouillage après le démarrage, KEK locale seule refusée en Locked | 0015 |
| A5 | Profils de pairs : traits, versionnage + CI, nommage `vendor-produit-mode`, `default` → `generic-ikev2`, `custom` « non validé » | Valider ; arrêter la liste finale | 0008 |
| A6 | Compatibilité au niveau tunnel + `require_mode: dedicated` | Valider | 0008 |
| A7 | Étagement routage Enclave / Tunnel / Binding, BIRD2 tables + pipes | Valider | 0007 |
| A8 | Objet binding N:N, garde-fous API, `on_delete: rebind_default` | Valider formellement | 0006 |
| A9 | Modalités Flex/Locked (arbre unique, CI double, flavor visible, promotion) | **Validé** le 2026-12-20 | 0010 |
| A10 | ZFS | **Validé** le 2026-12-20 | 0003 |
| A11 | Ne pas renommer root ; détails Locked/Flex | **Validé** le 2026-12-20 | 0016 |
| A12 | Backup : S3 Object Lock par défaut, Git/SSH, SFTP, **FTPS exclu** ; flux secrets `age` | **Validé** le 2026-12-20, amendé : S3 Object Lock par défaut + export Git de la configuration signée en HTTPS ; Git/SSH et SFTP retirés (ADR-0029) ; FTPS exclu | 0017 |
| A13 | Compte brise-glace console uniquement (pas web) | **Validé** le 2026-12-20 ; le compte ouvre la console fermée, menu sans shell, Flex et Locked (B27) | 0018 |
| A14 | WebAuthn dès la v1 (coût faible), FQDN obligatoire | Valider | 0018 |
| A15 | API/CLI sans mot de passe, mTLS/OIDC, jetons statiques Flex seulement | **Validé** le 2026-12-21 : jetons courts de 15 min par défaut (60 au plus) | 0018 |
| A16 | Chaîne OpenTofu → OpenBAO → token wrappé → cloison-init ; export Git signé | Valider | 0014 |
| A17 | Audit : Lynis + référentiel BP-028 maison | Valider | 0020 |
| A18 | Conventions de nommage des Enclaves supplémentaires (`ops`, `tenant-*`, `svc-*`) ; Enclaves par défaut fixées par ADR-0025 | Valider | 0004, 0025 |
| A19 | Chaîne de préparation : image 15.2 BASIC-CLOUDINIT ZFS, QEMU + NoCloud, contrôle bloquant « aucun interpréteur » en fin de personnalisation, puis artefacts poudriere (cible Locked) | **Validé** le 2026-12-20 | 0025 |
| A20 | API dans `system` sur socket Unix, relais HTTPS dans `mgmt` | **Validé** le 2026-12-21 : relais L4, TLS terminé dans l'API | 0025 |
| A21 | Syntaxe `cloison:` des sélecteurs d'interfaces ; défaut `byOrder` ; refus si correspondance ambiguë | **Validé** le 2026-12-20 | 0025 |
| A22 | Générateur de secrets : alphabet `[A-Za-z0-9]`, 64 car. par défaut (plancher 22), contraintes par profil, contournement limité à la robustesse et toujours visible | Valider | 0026 |
| A23 | Mini-PKI : AC par appliance/cluster, `nameConstraints`, certificats courts, ACME pour le public | **Validé** le 2026-12-25 : AC par cluster ou appliance, racine et deux intermédiaires (services, identités), P-384, nomades 1 an avec liste de révocation, CLI épinglant la racine ; dépend d'A3 et A4 | 0026 |
| A24 | SSH : échange de clés hybride ML-KEM en tête (`mlkem768x25519` conservé pour les clients actuels), AES-GCM seul, clé d'hôte P-384 | Validé le 2026-12-13 ; **sans objet** (aucun SSH, ADR-0029) | 0027, 0029 |
| A25 | SSH activable par le client : temporisé, Enclave `mgmt` seule, CLI `cloison` ; shell en Flex, CLI seul en Locked | Validé le 2026-12-13 ; **REMPLACÉ** par ADR-0029 (aucun SSH) | 0027, 0029 |
| A26 | Fédérés en SSH : certificats OpenSSH courts (mini-PKI/OpenBao après OIDC) plutôt que `sssd` | Validé le 2026-12-13 ; **caduc** (aucun SSH, ADR-0029) | 0027, 0029 |
| A27 | Politiques d'accès attachées aux comptes et groupes : source CIDR, canal, jours ISO (1 = lundi), plage en heure locale + fuseau IANA ; refus par défaut, droits additifs ; moteur de décision unique | Valider | 0028 |
| A28 | Comptes de service par certificats SSH courts demandés par l'API (mTLS), plus de clés dans `authorized_keys` ; le certificat n'est pas un second facteur, à compléter par clé non exportable ou approbation humaine | **Caduc** (aucun SSH, ADR-0029) ; garde-fous à reprendre pour les jetons API | 0028, 0029 |
| A29 | GéoIP et réputation : alias `geoip` et `iprep` avec corrections auditées, sources redistribuées ou directes, tables calculées par l'API, ordre réputation → exceptions → pays, garde-fous (signature, variation bornée, dernière version saine), défaut RIR + DB-IP, MaxMind et Spamhaus en sources directes | **Validé** le 2026-12-24, amendé : listes en paquets signés et versionnés, sans source directe ; sources communautaires ; trois deltas conservés, 20 % au plus par delta, `0.0.0.0/0` interdit ; signature partout ; alias d'exceptions rejeté pour l'instant (cible : portail à certificat client) ; reste OUVERT le placement du filtre derrière le port 443 (démultiplexage dans le relais recommandé) | 0035 |
| A30 | Dépôts : racine hors ligne et un intermédiaire par niveau (OID de politique sous 68176), CN réécrit en empreinte de la clé, P-384 (P-256 pour les miroirs tiers), un an au plus, CRL, jeton opaque au niveau souscrit, quotas gratuits (2 Gio par jour, 10 Gio par mois, sécurité à part), inscription limitée par source, frontal `cloison-repod` en Go, autorités hors du frontal | **Validé** le 2026-12-24, amendé : P-384 seulement ; inscription 1 par jour et 3 par an par adresse ; autorités et frontal intégrés au service de l'appliance ; conservation 30 jours, validité + 1 an, totaux sans limite ; indisponibilité acceptée en cas d'attaque au départ ; offres et prix hors chantiers ; reste OUVERT le stockage du compteur annuel (HMAC à clé annuelle recommandé) | 0036 |
| A31 | Classes d'adresses par interface : composition des groupes selon RFC 6890, défauts WAN et LAN, ancre pf en tête, exceptions ND et DHCP, refus en sortie WAN des sources privées non traduites ; cinquième macro-groupe « Extended considered private addresses » (CGNAT, banc d'essai), intitulé confirmé le 2026-12-24 | Valider | 0037 |
| A32 | Révision de l'API : désignation, préfixe `/api/v0/`, méthodes, opérations groupées, principes REST, documentation, routes du MVP | **Validé** le 2026-12-26 avec trois amendements : identifiant réutilisable et fixé à la création, routes courtes abandonnées, en-têtes `X-Force-Create` et `X-Force-Delete` ([référentiel](architecture/api-routes.md)) | 0038 |
| A33 | Session de l'interface web (cloisonos#22) : champ `transport` (`bearer` ou `cookie`) sur `POST /api/v0/session`, cookie `__Host-cloison-session` (`Secure`, `HttpOnly`, `SameSite=Strict`, durée de la session), jeton anti-CSRF dérivé du jeton de session et exigé par l'en-tête `X-CSRF-Token` pour toute écriture par cookie ; CSP et en-têtes de l'interface web ([référentiel § 6.1](architecture/api-routes.md)) | **Validé** le 2026-12-27 : session par cookie, jeton anti-CSRF dérivé, jeton Bearer inchangé pour la CLI. Reste ouvert : pile de l'interface à terme (sans framework aujourd'hui, cloisonos#48) | 0018, 0038, 0039 |
| A34 | Interface web : mise en page, mobile, densité, vues Enclaves et interfaces, règles automatiques, confirmations, clients nomades sur CSR, motif de révocation, route d'audit, export | **Validé** le 2026-12-27 : navigation latérale et cartes de détail, mobile cible réelle, densité réglable, vue dédiée des interfaces, règles automatiques en lecture seule parmi les autres, nom saisi ou case à cocher, CSR seulement, motif facultatif (255), `GET /api/v0/audit` à ajouter, JSON seulement | 0039 |
| A35 | Métriques : l'API relaie vers l'agent Alloy local une liste blanche de requêtes ; export Prometheus et S3 par Alloy ; Alloy validé comme dépendance au cas par cas | Principe **validé** le 2026-12-27 (une seule chaîne, compatibilité marché, authentification gardée) ; mise en œuvre à valider | 0040 |
| A36 | Chaîne interne de la mini-PKI à trois niveaux ; autorités émettrices (Tier 3) ; motif de révocation | **Validé** le 2026-12-27 : trois niveaux, Tier 3 seulement pour les intermédiaires qui signent sur CSR par l'API ; motif en corps JSON `{reason}` sur `DELETE`. Répartition proposée (« nomades » et « automates » sous « identités », « services » et « déverrouillage » sans Tier 3) : à confirmer | 0026 |
| A37 | Appliance non initialisée : les fichiers statiques de l'interface web restent servis, pour qu'elle affiche « appliance non initialisée » ; toutes les routes de l'API gardent le `503 not_initialized` (amende le « toute requête, `GET /` compris » du 2026-12-27, cloisonos#17) | **Validé** le 2026-12-27 : ces fichiers sont publics, identiques pour tous et sans donnée ; ni `cloison-authd` ni aucune route ne sont atteints. Sinon l'interface ne peut rien afficher avant l'initialisation ([référentiel § 7](architecture/api-routes.md), cloisonos#48) | 0018, 0039 |

## B. Questions sans réponse

1. **Marque CloisonOS** (ADR-0023) : recherche d'antériorité par un conseil en propriété industrielle (INPI, EUIPO, OMPI, recherche phonétique UE) ; caractère descriptif de « cloison » ; réservation des domaines `cloisonos` et de l'organisation GitHub `cloisonos`. *(La question « Aegix » est close : nom remplacé.)*
2. **Scaleway multi-AZ** : mécanisme de bascule (DNS, BGP, LB) avec Flexible IP zonale.
3. ~~**vTPM Scaleway** (et OVH) : disponibilité.~~ → **tranché** le 2026-12-26 (porteur) : pas de vTPM sur les instances cloud Scaleway et OVHcloud ; TPM physique sur Elastic Metal et Bare Metal (ADR-0015, révision du 2026-12-26).
4. ~~**RFC 8229** : support strongSwan actuel et clients (Windows, Android, macOS, iOS) ; client à recommander.~~ → **tranché** le 2026-12-21 (ADR-0019) : RFC 9329 (remplace le 8229), absent de strongSwan ; strongSwan durci (`cloison-ikev2d`) avec un processus Rust séparé pour le TCP (`cloison-ikev2-tcpd`) ; client nomade : FortiClient 7.4.3, à valider sur le banc (lab#2). Aucun client natif ne fait d'IKEv2 sur TCP.
5. **Injection en mémoire** : cartographie des démons compatibles (strongSwan VICI, HAProxy runtime API, BIRD, modules DNS/DHCP/NTP, CrowdSec).
6. **Implémentations des modules** DNS (service aux usagers), DHCP : non choisies. ~~NTP~~ → **tranché** le 2026-12-20 : ntpd-rs, NTS obligatoire, démon dans `mgmt` avec lien inter-Enclave vers `edge` (ADR-0030). ~~Résolution DNS de la plateforme~~ → **tranchée** le 2026-12-21 : DNS over TLS vers FDN, `ns0.fdn.fr` et `ns1.fdn.fr` (ADR-0031).
7. ~~**`flua`** dans la base FreeBSD~~ → **tranché** le 2026-12-20 : retiré de l'image finale dès maintenant, Flex comme Locked, avec nuageinit et l'installateur qui l'utilisent ; il ne sert plus que pendant la préparation (ADR-0012, ADR-0025 § 4). Le Lua du chargeur de démarrage (`/boot/lua`) est hors règle. Conséquence : B29.
8. **Usages de FIB** au-delà des cas listés ; taille du pool par Enclave.
9. **AWS BFD** : confirmer l'absence. **Scaleway S2S** : TS réellement négociés, BFD.
10. **Sonde** : valeur par défaut si filtres bogons des pairs rejettent TEST-NET-3.
11. **Clés physiques** pour la console/hors web : conserver en backlog ?
12. **Durée de rétention n** minimale des configurations.
13. ~~**Mono-interface**~~ → **tranché** le 2026-12-20 : IPv6 ULA (`fc00::/7`, plus le lien local) et `100.64.0.0/10` acceptées en plus du RFC 1918 ; toute autre adresse refusée et journalisée (ADR-0025 § 2).
14. ~~**`byAddress`**~~ → **tranché** le 2026-12-20 : découverte DHCP dans une jail VNET transitoire, puis déplacement de l'interface vers son Enclave (ADR-0025 § 3).
15. ~~**`byOrder`** avec des pilotes différents~~ → **tranché** le 2026-12-20 : refus au démarrage si les interfaces candidates ont des pilotes différents ; le diagnostic demande `byMAC` ou `byName` (ADR-0025 § 3).
16. ~~**Métadonnées cloud** par HTTP~~ → **tranché** le 2026-12-20 : datasources sans réseau en priorité (NoCloud, config-drive) ; datasources HTTP (Scaleway `169.254.42.42`) lues depuis la jail qui porte l'interface et transmises à `system` par socket (ADR-0025).
17. ~~**nuageinit** : présence dans l'image 15.2~~ → **confirmé** le 2026-12-12 (ADR-0025 § 4). nuageinit et `flua` sont retirés de l'image finale (B7, 2026-12-20) ; `cloison-init` (Go) les remplacera.
18. **Organisation GitHub** (ADR-0023) : renommer `Cloison-OS` ou réserver une seconde organisation `CloisonOS` (recommandé : réserver, ne pas renommer). Graphie et variantes du logo : tranchées le 2026-12-12.
19. **Compte initial et secrets** (ADR-0026, ADR-0018) : ~~TOTP ou exception console~~ → **TOTP imposé, console comprise** (2026-12-12). Reste : garde-fous de son accès au vault, enrôlement à la première connexion, codes de secours.
20. **Limites PSK des équipements tiers** (ADR-0026) : longueur et alphabet réels, à porter dans les profils de pairs.
21. ~~**Algorithmes SSH Flex**~~ → **tranché** le 2026-12-13 pour les signatures (ADR-0027 : pas d'Ed25519, P-256/P-384/P-521, RSA 4096 services). A24 validée le 2026-12-13.
22. ~~**Ensembles pkgbase**~~ → **tranché** le 2026-12-20 : base gérée paquet par paquet acceptée jusqu'au dépôt CloisonOS, avec un contrôle à chaque montée de version (comparaison avec les ensembles FreeBSD, alerte sur tout nouveau paquet) (ADR-0012).
23. ~~**TOTP en SSH**~~ → **tranché** le 2026-12-13 : module `pam_cloison_totp` (HMAC-SHA-256/512, ADR-0027 § 7). Reste B25.
24. ~~**Signatures SSH post-quantiques**~~ → **sans objet** (aucun SSH, ADR-0029). Historique : (ADR-0027) : `ssh-mldsa44-ed25519` (OpenSSH 10.6) repose sur Ed25519, exclu ; exception de test ou attente d'un hybride NIST.
25. **Graines TOTP au repos** (ADR-0027 § 7, console : ADR-0029 § 3) : en clair (root, 0600) dans `/var/db/cloison/totp` ; cible : vérification par `cloison-secretd` sans exposer la graine.
26. **Politiques d'accès** (ADR-0028) : coupure ou rétrogradation des sessions en fin de plage ; refus explicite ou non ; usage unique des certificats SSH par `AuthorizedPrincipalsCommand` (à tester).
27. ~~**Brise-glace en Locked**~~ → **tranché** le 2026-12-20 : console ouverte en Locked au compte local + TOTP, menu de la console fermée sans shell ni accès root ; shell `doas` limité en Flex seulement (ADR-0016, ADR-0017, ADR-0029).
28. **Consoles des fournisseurs** (ADR-0029) : port série, noVNC/KVM (Scaleway, OVHcloud), Proxmox ; disposition du clavier et encodage des accents (tolérance AZERTY, § 6) à tester.
29. ~~**Compte initial sans cloud-init**~~ → **tranché** le 2026-12-20 : le compte initial est **toujours** créé au premier démarrage sur la console fermée (état « non initialisé », API fermée), jamais par cloud-init, même après `cloison-init` ; phrase de passe générée dans l'alphabet des codes de secours (6 × 5 lettres), enrôlement TOTP, codes de secours (ADR-0018, ADR-0026, ADR-0014).
30. ~~**Plafond de débit par tunnel nomade**~~ → **tranché** le 2026-12-23 : défaut **20 Mbit/s en réception, 10 Mbit/s en envoi** par tunnel, en Mbit/s, paramétrable (ADR-0034). Reste à instruire avec la tâche : mécanisme (`dummynet` proposé), tolérance aux pointes, 50/20 Mbit/s proposé en tunnel complet.
