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
| Phrase de passe du compte initial : générée par l'appliance dans l'alphabet des codes de secours (`bcdefghjknprstuvx`, mêmes touches en AZERTY, QWERTY et QWERTZ), 6 groupes de 5 lettres (≈ 122 bits) ; même format à chaque rotation | DÉCIDÉ (2026-12-20, B29) |
| Compte initial **créé au premier démarrage sur la console** (jamais par cloud-init, ni avant ni après `cloison-init`) : l'appliance démarre en état « non initialisé » sur la console fermée, l'API reste fermée ; la phrase de passe est générée par l'appliance et affichée une seule fois ; **console uniquement, jamais web**, alerte à chaque usage + rotation forcée ; il ouvre la console fermée (menu sans shell), Flex et Locked | DÉCIDÉ (2026-12-20, A13, B27, B29) |
| Enrôlement TOTP du compte initial à la création du compte sur la console, avant toute autre action, puis affichage des codes de secours ; graine affichée en base32 et en QR code texte ; jamais transmise par cloud-init | DÉCIDÉ (2026-12-20, B29) |
| Codes de secours à usage unique (générés, ADR-0026) en second facteur de repli du compte initial : perte du terminal TOTP, dérive d'horloge sans NTP ; chaque usage alerte et invalide le code | DÉCIDÉ (2026-12-13, ADR-0029 § 4) ; format insensible à la disposition du clavier PROPOSÉ |
| Console : compte + TOTP (compte initial compris) ; passkey impossible ; phrases de passe | PROPOSÉ |
| API/CLI sans mot de passe stocké : compte local + TOTP (ou code de secours) ou OIDC device flow → jeton court, **15 min par défaut**, réglable jusqu'à 60 min | DÉCIDÉ (2026-12-21, A15) |
| Automatisation : mTLS courte durée (mini-PKI de l'appliance ou PKI OpenBAO) ou OIDC client credentials, limités à une Enclave et un rôle ; vérification mTLS dans l'API, dans `system` (ADR-0025 § 5) | DÉCIDÉ (2026-12-21, A15) |
| Jetons statiques Flex uniquement (et standalone sans PKI), expiration obligatoire | DÉCIDÉ (2026-12-21, A15) |
| Vérification des identifiants de l'API par **`cloison-authd`** (dépôt helpers), seul composant privilégié de la connexion : démon C root, socket Unix réservé à l'utilisateur de l'API (`getpeereid`), pile PAM `cloison-api` (`pam_unix` puis `pam_cloison_totp`) ; répond accepté ou refusé, jamais de secret. L'API reste sans privilège | DÉCIDÉ (2026-12-21, porteur, cloisonos#19) |
| Comptes admis à l'API : membres du groupe **`cloison-admin`** seulement ; le compte initial n'en est jamais membre (console seulement). Les autres comptes sont refusés **avant** PAM : des essais par le réseau ne font pas monter leur compteur d'échecs TOTP et ne peuvent pas verrouiller l'accès de secours à la console | DÉCIDÉ (2026-12-21, porteur, cloisonos#19) |
| Échecs de connexion indistincts (même réponse, délai plancher de 1,5 s, motif réel à l'audit seulement) ; limitation à 10 échecs par 5 min, par origine et par compte saisi ; seule l'empreinte SHA-256 des jetons est gardée | PROPOSÉ (mise en œuvre, cloisonos#19) |
| Pas de SSH en Locked | REMPLACÉ par ADR-0027 (2026-12-13), lui-même REMPLACÉ par ADR-0029 : **aucun SSH**, ni livré ni activable, Flex comme Locked (DÉCIDÉ 2026-12-13) |
| Voies d'administration : API (comptes locaux et fédérés) et console des fournisseurs/hyperviseurs (série, noVNC/KVM, Proxmox), **console réservée aux comptes locaux + TOTP** (brise-glace) | DÉCIDÉ (2026-12-13, ADR-0029) |

## Révision 2026-12-12
Le compte initial n'est plus exempté du TOTP (arbitrage porteur, ADR-0026 § 5) : le compte le plus puissant, qui peut lire les secrets du vault, ne peut pas être le moins protégé. La dérive d'horloge, que l'exemption couvrait, est reportée sur les codes de secours.

## Révision du 2026-12-24 : CLI `cloison` (porteur, arbitrage de cloisonos#34)
1. **Session de la CLI dans un fichier** (DÉCIDÉ) : le jeton court (15 min par défaut) est conservé entre deux commandes dans un fichier propre à l'utilisateur, en mode 0600, comme le font les outils équivalents. Aucun mot de passe ni code TOTP n'y est écrit ; seul le jeton, qui expire. `cloison logout` révoque le jeton côté API et supprime le fichier. Emplacement et refus d'un fichier aux droits trop larges : PROPOSÉ (`$XDG_CONFIG_HOME/cloison/`, refus si le fichier ou son répertoire est lisible par d'autres).
2. **Saisie des identifiants hors terminal** (DÉCIDÉ) : réservée aux binaires de test, par une étiquette de compilation. Le binaire livré ne lit les secrets que depuis un terminal (« ce qui n'est pas compilé ne peut pas être activé »).
3. **Confiance dans le certificat de l'API** (DÉCIDÉ) : la mini-PKI de l'appliance (ADR-0026, A23) est **prioritaire**, pour partir propre dès le départ : la CLI vérifiera le certificat de l'API par l'autorité de l'appliance, avec la vérification standard de TLS. D'ici là, l'épinglage par empreinte (`-fingerprint` ou `CLOISON_FINGERPRINT`, sans fichier d'hôtes connus) reste le seul mode, et l'alerte d'analyse qu'il provoque n'est pas écartée.

## Révision du 2026-12-26 : CLI, choix de mise en œuvre (porteur)
1. **Emplacement du fichier de jeton** (DÉCIDÉ ; remplace le PROPOSÉ du point 1 de la révision du 2026-12-24) : `%LocalAppData%\cloison\` sous Windows, `~/Library/Application Support/cloison/` sous macOS, `$XDG_CONFIG_HOME/cloison/` sous Linux et BSD ; fichier en 0600, refusé si lui ou son répertoire est lisible par d'autres.
2. **`logout` sans API joignable** (DÉCIDÉ) : le fichier est supprimé quand même, et l'échec de la révocation est signalé ; le jeton expire de lui-même.
3. **Confiance** (DÉCIDÉ, ADR-0026, révision du 2026-12-25) : la CLI vérifie la chaîne et le nom d'hôte par la vérification standard de TLS, avec la racine de l'appliance pour seule autorité ; l'épinglage du certificat de l'API disparaît (cloisonos#34). Choix de mise en œuvre validés :
   - **Ancre** : l'empreinte SHA-256 de la racine (`-fingerprint`) ou la racine elle-même (`-ca`, fichier `root.crt` ou profil) ; `-ca` suffit seule ; si les deux sont données, elles doivent concorder.
   - **Obtention de la racine par l'empreinte** : `cloison-apid` sert la chaîne complète, racine comprise (RFC 8446 § 4.4.2). Une première poignée de main, vérifiée contre un ensemble de racines vide, échoue avant tout envoi de données ; la CLI n'en retient que la racine auto-signée dont l'empreinte correspond, puis se reconnecte avec la vérification standard. Aucun point d'API non vérifié n'est nécessaire.
   - **Racine conservée sur le poste** après cette première vérification, dans le répertoire des sessions (mêmes droits), associée à l'adresse et au nom vérifié : une seule poignée de main ensuite. Une ancre fournie qui diffère de la racine conservée est refusée, jamais remplacée sans demande explicite ; `logout` ne la supprime pas.
   - **Nom vérifié** : l'hôte de `-api`, sinon `-server-name`. L'image ajoute l'adresse d'administration aux noms du certificat de l'API, pour que `-server-name` reste exceptionnel.
