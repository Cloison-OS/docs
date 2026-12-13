# ADR-0027 — SSH : activation, algorithmes et clés par population

- **Statut** : **REMPLACÉ** par [ADR-0029](ADR-0029-admin-access-no-ssh.md) (2026-12-13) pour §§ 1–6 : aucun SSH dans le produit. § 7 (module TOTP) conservé et réaffecté à la console. Historique ci-dessous : DÉCIDÉ le 2026-12-13 (§§ 1–4, 6 et 7)
- **Liens** : [ADR-0009](ADR-0009-crypto-policy.md) (crypto ANSSI), [ADR-0010](ADR-0010-release-flavors.md) (Flex/Locked), [ADR-0016](ADR-0016-privilege-model.md) (privilèges), [ADR-0018](ADR-0018-authentication.md) (authentification), [ADR-0026](ADR-0026-secret-generation-mini-pki.md) (mini-PKI) ; mise en œuvre Flex : rôle Ansible `hardening` (dépôt `build`)

## Contexte
Le rôle `hardening` (BP-028 R79) a posé une première liste d'algorithmes SSH qui laissait ouverte la famille 25519 (question B21). Le porteur a fixé une liste blanche, une répartition des types de clés par population, et la place de sshd dans l'image.

## 1. Clés d'authentification par population [DÉCIDÉ]

| Population | Groupe Unix (Flex) | Types acceptés | Justification |
|---|---|---|---|
| Utilisateurs fédérés | `cloison-federated` | ECDSA P-256 (`ecdsa-sha2-nistp256`, `sk-ecdsa-sha2-nistp256@openssh.com`, `webauthn-sk-ecdsa-sha2-nistp256@openssh.com`) | Compatibilité passkeys, clés FIDO2 et WebAuthn |
| Utilisateurs locaux non fédérés (avec TOTP) | `cloison-local` | ECDSA P-384 (`ecdsa-sha2-nistp384`) | Niveau supérieur pour les comptes hors fournisseur d'identité |
| Comptes de service | `cloison-service` | ECDSA P-521 (`ecdsa-sha2-nistp521`) ou RSA 4096 (`rsa-sha2-512`, `rsa-sha2-256`) | Automatisation ; RSA jamais pour un humain |

- **Ed25519 (`ssh-ed25519`) exclu**, par simplification : le référentiel ANSSI n'est pas explicite à son sujet.
- **RSA** : SHA-2 uniquement ; taille **figée à 4096 bits** dès maintenant (l'ANSSI admet 2048 jusqu'en 2030, 3072 à partir de 2031). `RequiredRSASize 4096`.
- Seuls les membres des trois groupes peuvent se connecter (`AllowGroups`) ; un bloc `Match Group` restreint les types de clés de chaque population.

## 2. sshd dans l'image [DÉCIDÉ]
- **sshd n'est pas activé** dans l'image finale (Flex comme Locked) : le rôle `finalize` pose `sshd_enable=NO`. Le banc le garde actif pour rejouer la personnalisation.

## 3. Activation par le client [DÉCIDÉ 2026-12-13]
À la manière d'un ESXi, l'activation de SSH par le client n'est pas proscrite :
- activation **explicite** par l'API, la CLI ou la console, **temporisée** (arrêt automatique après une durée choisie, par défaut 60 min), journalisée et signalée ;
- écoute **dans l'Enclave `mgmt` uniquement** ;
- la session aboutit au **CLI `cloison`** (`ForceCommand`), avec le même périmètre que l'accès console : Flex peut ouvrir un shell (`doas` limité, ADR-0016) ; **Locked : CLI seul, aucun shell** (révise la proposition « aucun SSH en Locked », ADR-0010 et ADR-0018).
- TOTP exigé pour la population `cloison-local` : `AuthenticationMethods publickey,keyboard-interactive` avec un module PAM TOTP (§ 7).

## 4. Échange de clés et chiffrements [DÉCIDÉ 2026-12-13]
- **Échange de clés** : `mlkem768nistp256-sha256`, `mlkem768x25519-sha256`, puis `ecdh-sha2-nistp384`, `ecdh-sha2-nistp521`, `ecdh-sha2-nistp256`. Les hybrides post-quantiques passent en tête, conformément aux orientations de l'ANSSI (hybridation). `mlkem768x25519` est conservé : c'est le seul hybride des clients OpenSSH courants (le client OpenSSH 10.2 d'Ubuntu 26.04 ne propose pas `mlkem768nistp256`, vérifié le 2026-12-13), et ML-KEM protège la session même si X25519 était mis en défaut. Sans lui, ces clients perdent tout échange post-quantique.
- **Chiffrements** : `aes256-gcm@openssh.com`, `aes128-gcm@openssh.com` ; ChaCha20-Poly1305 retiré.
- **Clé d'hôte** : ECDSA P-384 seule, générée au premier démarrage de chaque instance (script rc `cloison_sshhostkey`) ; les générateurs RSA, ECDSA P-256, Ed25519 et ML-DSA de la base sont désactivés.

## 5. Signatures post-quantiques [À TESTER]
- Cible à moyen terme : signatures hybrides classique + post-quantique, conformément aux orientations de l'ANSSI.
- OpenSSH 10.6 (FreeBSD 15.2) propose `ssh-mldsa44-ed25519` ; le client d'Ubuntu 26.04 (10.2) ne le connaît pas.
- **Conflit** : le seul hybride disponible repose sur Ed25519, exclu au § 1. À tester comme exception explicite, ou à attendre un hybride sur courbe NIST.

## 6. Utilisateurs fédérés [DÉCIDÉ 2026-12-13]
- `sssd` existe pour FreeBSD (`sssd2` 2.13.1), mais il apporte LDAP/Kerberos et un démon de cache privilégié sur l'appliance.
- Retenu : **certificats OpenSSH courts** émis par la mini-PKI (`cloison-secretd`) ou OpenBao après authentification OIDC (`cloison login`, device flow, ADR-0018) ; sshd n'a besoin que de `TrustedUserCAKeys` et de principals par population, sans annuaire sur l'appliance.

## 7. TOTP en SSH [DÉCIDÉ 2026-12-13 ; réaffecté à la console par ADR-0029 § 3]
- Les modules PAM TOTP disponibles pour FreeBSD (`pam_oath` 2.6.14, `pam_google_authenticator` 1.11) ne gèrent que **HMAC-SHA-1** (vérifié dans leurs binaires le 2026-12-13), contraire à l'ADR-0009. Retenu (porteur) : un **module CloisonOS**, `pam_cloison_totp` (dépôt `helpers`, C).
- TOTP RFC 6238 en **HMAC-SHA-256** (défaut) ou SHA-512 ; SHA-1 non compilé. Graine générée par l'appliance (ADR-0026), affichée une seule fois, activée après un premier code valide (`cloison-totp enroll`). Anti-rejeu, fenêtre ±1 période, verrouillage après 5 échecs (300 s), échec fermé.
- sshd : `UsePAM yes` ; population `cloison-local` : `AuthenticationMethods publickey,keyboard-interactive:pam`. La pile PAM `auth` de sshd ne contient que le TOTP (jamais de mot de passe).
- Compilation sur un builder FreeBSD (l'appliance n'a pas de compilateur), vecteurs de la RFC 6238 en test ; l'automatisation utilise la population `cloison-service`.
- [OUVERT] Graines en clair sur disque (root, 0600) : écart au modèle « aucun secret au repos en clair » ; cible : vérification déléguée à `cloison-secretd` (B25).
- Limite : Google et Microsoft Authenticator ignorent SHA-256 ; applications compatibles : Aegis, FreeOTP, 2FAS, Bitwarden, 1Password, KeePassXC.

## Conséquences
- Rôle `hardening` : groupes de populations, blocs `Match Group`, clé d'hôte P-384, `RequiredRSASize 4096`. Rôle `finalize` : `sshd_enable=NO` (variable `cloison_image_sshd_enabled`).
- Banc : clé d'administration ECDSA P-384 (`~/.ssh/cloisonos_lab_ecdsa384`), compte `cloison` dans `cloison-local`.
- Questions : B21 et B23 tranchées ; A24, A25, A26 validées le 2026-12-13 ; restent B24, B25.
