# Modèle de sécurité : secrets, privilèges, authentification, reprise

## 1. Secrets sur l'appliance

### 1.1 Principe [DÉCIDÉ — cible]
Aucun secret au repos en clair ; chaque démon reçoit ses secrets **en mémoire**. Le durcissement umask/ACL/montages protège d'un utilisateur local, pas d'un compromis root, d'une sauvegarde ni d'un **snapshot de volume côté CSP** (point sensible SecNumCloud).

| Démon | Injection |
|---|---|
| strongSwan | PSK et clés via **VICI** dans charon, rien dans `swanctl.conf` |
| HAProxy | certificats/clés via **runtime API** (stats socket), pas de PEM sur disque |
| BIRD2 | mots de passe BGP / TCP-AO dans un include rendu sur **tmpfs sans swap**, réservé au jail, détruit après chargement |
| Autres | rendu éphémère en mémoire, jamais sur ZFS |

À faire : cartographier quels démons acceptent l'injection en mémoire (fixe la faisabilité).

### 1.2 `cloison-secretd` [DÉCIDÉ — cible]
- Démon Go ; secrets en mémoire (`mlock`, pas de core dump) ; distribution par **socket Unix** avec **politique par Enclave** (un jail ne voit que ses secrets), Capsicum.
- Source de vérité : **OpenBAO** ; `secretd` = cache avec leases, rafraîchi, révocable à distance. Pas d'OpenBAO complet embarqué.
- **Cache local scellé toujours requis** (DÉCIDÉ) : OpenBAO peut être injoignable au boot, l'appliance portant elle-même le réseau.
- **Version minimale** (cloisonos#9, A44, 2026-12-28) [DÉCIDÉ] : séparée de l'API, utilisateur dédié, Capsicum avant toute lecture de secret, deux opérations réservées à l'uid de l'API, tout le reste refusé ([ADR-0015, révision du 2026-12-28](../decisions/ADR-0015-secrets-management.md)).

  | Processus | Détient | Compromis, il donne |
  |---|---|---|
  | `cloison-apid` (exposée au réseau) | sa clé TLS en mémoire, les sessions ouvertes | l'usurpation de l'API jusqu'à l'échéance de son certificat (7 jours au plus), les sessions ; ni racine, ni intermédiaire, ni cache |
  | `cloison-secretd` (sans réseau) | cache scellé, clé locale, KEK, DEK, clés de la mini-PKI | tout ; joignable seulement par le socket |
  | root | tout, par définition | tout |

- Locked : `secretd` obligatoire, aucun secret sur disque. Flex : `secretd` aussi, fallback fichier chiffré toléré [PROPOSÉ].

### 1.3 Clés du cache scellé
> **Arbitré le 2026-12-26 (A3)** : contre-proposition retenue, pepper fixe, second facteur obligatoire en cluster ; voir [ADR-0015, révision du 2026-12-26](../decisions/ADR-0015-secrets-management.md#révision-du-2026-12-26--arbitrages-a3-et-a4-porteur).

Proposition du porteur : clé symétrique **CBC compilée** dans `cloison-secretd`, **2 slots** numérotés (nouvelle + précédente), rotation à chaque release, rechiffrement à la montée de version ; source externe OpenBAO/Vault au choix du client.

Contre-proposition [PROPOSÉ — en attente] :
- **Garder** la rotation 2 slots numérotés + rechiffrement à la montée.
- **Pas de clé compilée commune** : extractible du binaire public → déchiffre tous les clients (cf. FortiGate **CVE-2019-6693**). Valeur compilée tolérée comme **pepper HKDF** uniquement.
- **AEAD** (AES-256-GCM ou ChaCha20-Poly1305), pas CBC (non authentifié, padding oracle).
- Hiérarchie **DEK → KEK → facteur de scellement** ; **KEK par appliance**, aléatoire à l'installation ; rotation 2 slots appliquée à la KEK.
- Facteurs de scellement : **vTPM** (lié à l'état de boot) / **unseal par le pair du cluster** (Shamir entre les 2 nœuds multi-AZ ; **défaut recommandé**) / **OpenBAO/Vault Transit** externe / **mode dégradé** explicite (socle seul : `default`, sonde, management ; l'appliance attend).
- À dire au client : sans vTPM ni facteur externe, aucun schéma local ne résiste à un snapshot complet du disque.

Référence FortiGate : clé statique commune (CVE-2019-6693) ; `private-data-encryption` depuis FortiOS 6.4 (clé saisie par l'admin, désactivée par défaut) ; scellement TPM sur modèles physiques seulement ; FortiGate-VM sans TPM ; fuite d'environ 15 000 configurations en janvier 2025. Argument commercial : KEK unique par appliance par défaut, AEAD, unseal par pair, vTPM dès que disponible.

### 1.4 Standalone sans vault ni pair [DÉCIDÉ 2026-12-26, A4]
> Données chiffrées (ZFS natif) avec la KEK, déverrouillage après le démarrage, KEK locale seule refusée en Locked ; pas de vTPM sur les instances cloud Scaleway et OVHcloud. Voir [ADR-0015, révision du 2026-12-26](../decisions/ADR-0015-secrets-management.md#révision-du-2026-12-26--arbitrages-a3-et-a4-porteur).

1. **vTPM/TPM** auto-détecté et activé.
2. Sinon KEK locale verrouillée par couches : lisible **uniquement par l'uid dédié de `cloison-secretd`** (MAC `mac_bsdextended`/ugidfw) ; **securelevel ≥ 2** (pas d'écriture disque brute, pas de chargement de module, drapeau `schg` inamovible ; les règles de pf ne sont figées qu'au niveau 3) ; dataset ZFS dédié démonté après chargement. Limite : protège d'un compromis logiciel à chaud, **pas d'un snapshot disque**.
   > **État au 2026-12-28** [DÉCIDÉ, A44] : uid dédié, dataset dédié et mémoire verrouillée en place. `mac_bsdextended` (avec les jails de J2) et `securelevel` 2 reportés après essais sur le banc ; `schg` réservé aux binaires et aux scripts rc ; le dataset reste monté (ADR-0015, révision du 2026-12-28, points 7 et 11).
3. Option : **unseal opérateur** à la console (passphrase ou clé PIV/FIDO), incompatible avec un reboot sans intervention.

## 2. Modèle de privilèges

- Le porteur a proposé de renommer root et d'empêcher les utilisateurs finaux de devenir root (sauf Flex).
- Contre-proposition [PROPOSÉ] : **ne pas renommer root** (l'uid 0 compte, casse des outils, gain d'obscurité) ; rendre root **inatteignable** :
  - **Locked** : root verrouillé, pas de login root, console `insecure` dans `/etc/ttys` (single-user exige un mot de passe inexistant), **`su` retiré de la build, ni sudo ni doas**, administration **uniquement via l'API RBAC par Enclave**, pas de SSH.
  - **Flex** : shell d'administration avec `doas` limité et journalisé.
- **DÉCIDÉ : pas de break-glass en Locked** (défi signé par clé hors ligne écarté) ; recours = **reconstruction** à la dernière bonne configuration connue.

## 3. Sauvegarde, versions, rollback, console

Exigences DÉCIDÉES (porteur) : backup natif multi-protocoles fiable ; **n dernières configurations** sur l'appliance ; retour à une configuration antérieure **au boot depuis la console CSP** (Scaleway, OVH noVNC, série, KVM) ; console CSP = **console fermée** avec paramétrage minimal et rescue.

Propositions [PROPOSÉ] :
- Chaque changement validé = **version de config** (numéro, horodatage, auteur, hash, signature) sur dataset dédié + **snapshot ZFS** ; **boot environments** pour l'OS → deux axes de rollback (config, OS). Rétention n paramétrable avec minimum imposé.
- Cibles externes : **S3 avec Object Lock** (défaut recommandé, Scaleway/OVH), **Git sur SSH**, **SFTP**. **FTPS exclu** (proposé par le porteur dans la liste, écarté en revue : vieillissant, crypto souvent faible, mauvais avec le filtrage) — à confirmer.
- **Deux flux séparés** : configuration (sans secrets, signée) ; secrets chiffrés pour une **clé publique client** (type `age`, idéalement hors ligne) pour réensemencer `secretd`.
- **Console fermée TUI** sans shell : état (interfaces, tunnels, sonde), IP de management minimale, choix d'une configuration antérieure (date, auteur, résumé de diff), boot sur un BE précédent, diagnostic (ping, traceroute, état des SA), remise usine puis restauration.
- Règles : le rollback **ne ressuscite jamais** les identités révoquées (certificats, comptes, secrets tournés) ; chaque rollback est **journalisé et alerté**.

## 4. Authentification

DÉCIDÉ (porteur) :
- **TOTP natif** sur tous les comptes permettant de gérer ou d'accéder à l'appliance, console comprise.
- Web : bloc 1 = liste des **SSO** enregistrés + « **continue with your passkey** » ; bloc 2 visuellement séparé = **comptes locaux + TOTP** (login / mot de passe).
- Clés physiques : priorité basse, sauf si la gestion est simple.

Propositions [PROPOSÉ] :
- **WebAuthn** (passkeys + clés physiques) presque gratuit en Go (`go-webauthn`), y compris sans SSO ; exige un **FQDN** stable (RP ID, ex. `fw-par1-a.mgmt.client.fr`), sinon seul le bloc local + TOTP fonctionne.
- **Compte brise-glace initial** : hash **argon2id** (ou bcrypt) défini par cloud-init, phrase de passe longue, **avec TOTP, console comprise** (DÉCIDÉ 2026-12-12), **console uniquement** (éventuellement interface de management locale, jamais une interface exposée), **alerte à chaque usage + rotation forcée**. Enrôlement TOTP à la première connexion console (graine en base32 et QR code texte, jamais dans cloud-init) ; **codes de secours** à usage unique en repli (perte du terminal TOTP, dérive d'horloge quand NTP tombe).
- **Console** (série/KVM/noVNC, sans presse-papier, hors ligne) : compte + TOTP, compte initial compris ; **passkey impossible** ; privilégier des phrases de passe.
- **API/CLI : jamais de mot de passe**. Humains : `cloison login` via **OIDC device flow** (si SSO) ou compte local + TOTP → **jeton court** (15–60 min) avec RBAC. Automatisation (provider OpenTofu, AWX, Squest) : **mTLS à courte durée** (PKI OpenBAO) ou **OIDC client credentials**, scopés par Enclave et rôle. Jetons statiques : **Flex uniquement** (et standalone sans PKI), expiration obligatoire, périmètre restreint, révocables. **Pas de SSH en Locked.**

## 5. VPN d'accès distant

- DÉCIDÉ : **pas de VPN SSL**. Orientation porteur : **IKEv2 sur TCP** (RFC 8229) avec authentification interactive 2FA (TOTP et clés physiques). WireGuard rejeté pour l'accès utilisateur (paire de clés seule, pas de MFA interactive), pertinent en site-à-site.
- Proposé : authentification multiple **RFC 4739** dans strongSwan : **certificat utilisateur sur clé PIV/smartcard** (YubiKey/Nitrokey, PKCS#11, non exportable, PIN) + **EAP-RADIUS** (EAP-GTC/TTLS) vers **privacyIDEA** (ou FreeRADIUS) pour le TOTP. FIDO2/WebAuthn n'existe pas dans IKE. PKI via OpenBAO.
- Risque : RFC 8229 non supporté par les clients natifs Windows/Android, variable macOS/iOS → client à fournir/recommander (app strongSwan, NCP…). Support strongSwan récent non vérifié.
