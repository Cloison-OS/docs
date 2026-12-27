# ADR-0029 — Accès d'administration : API et console, aucun SSH ; TOTP console et codes de secours

- **Statut** : **DÉCIDÉ** (2026-12-13, porteur) pour §§ 1–3 et le principe des codes de secours (§ 4) ; format des codes, tolérance de disposition clavier et recalage d'horloge **PROPOSÉ** (§§ 4–6)
- **Remplace** : [ADR-0027](ADR-0027-ssh-policy.md) §§ 1–6 (SSH dans le produit) ; la partie certificats SSH de l'[ADR-0028](ADR-0028-access-policies.md) § 4
- **Liens** : [ADR-0016](ADR-0016-privilege-model.md) (privilèges), [ADR-0018](ADR-0018-authentication.md) (authentification), [ADR-0026](ADR-0026-secret-generation-mini-pki.md) (secrets générés), [ADR-0010](ADR-0010-release-flavors.md) (Flex/Locked)

## Contexte
L'ADR-0027 gardait SSH comme option activable par le client, à la manière d'un ESXi. Après examen des comptes de service, des politiques d'accès et des certificats SSH (ADR-0028), le porteur retient qu'il ne faut **pas proposer SSH du tout**. Même activable à la demande, il reste une surface et une incitation aux bricolages.

## 1. Pas de SSH [DÉCIDÉ]
- **sshd n'est ni livré ni activable** dans les images, Flex comme Locked. Il n'y a plus d'activation par le client : cela remplace l'ADR-0027 § 3.
- OpenSSH (serveur) est **retiré de la build**, pas seulement désactivé.
- **Le banc n'est pas concerné** : la personnalisation par Ansible passe par SSH (ADR-0025 § 4). Le rôle `finalize` retire sshd et ses clés en fin de chaîne, et le contrôle de fin de personnalisation vérifie son absence.
- Le rôle `ssh_totp` (dépôt `build`) ne sert plus qu'au banc ; le module `pam_cloison_totp` est réaffecté à la console (§ 3).

## 2. Voies d'administration [DÉCIDÉ]

| Voie | Comptes admis | Authentification |
|---|---|---|
| **API** (et CLI `cloison`, IHM) | locaux et fédérés | ADR-0018 : OIDC, ou compte local + TOTP ; automatisation par mTLS ou OIDC client credentials |
| **Console** : port série, noVNC/KVM des fournisseurs (Scaleway, OVHcloud), console Proxmox | **comptes locaux uniquement** | mot de passe + **TOTP embarqué** ; c'est l'accès **brise-glace** |

- La console ne dépend d'aucun service externe : ni fournisseur d'identité, ni coffre, ni NTP (§ 5).
- L'accès à la console du fournisseur est lui-même protégé par l'IAM du fournisseur (avec MFA côté client), ce qui ajoute une couche.

## 3. TOTP console [DÉCIDÉ]
- Le module `pam_cloison_totp` (ADR-0027 § 7 : HMAC-SHA-256/512, anti-rejeu, verrouillage, échec fermé) est branché sur la pile PAM `login` au lieu de `sshd`.
- L'invite affiche **l'heure système (UTC) et l'état NTP**. L'heure n'est pas un secret, et l'opérateur voit qu'un refus vient d'une horloge fausse et non d'un mauvais code.
- L'invite rappelle d'utiliser **le pavé numérique**, dont les chiffres ne dépendent pas de la disposition du clavier.
- **Mise en œuvre Flex (2026-12-13)** : rôle `totp` (dépôt `build`). Pile `login` : `pam_unix` puis `pam_cloison_totp console`, tous deux `required` : les deux sont toujours demandés et un refus ne dit pas lequel a échoué ; `pam_self` retiré. L'état NTP vient du noyau (`ntp_adjtime`). [PROPOSÉ] La saisie du code est **visible** à la console, pour repérer une disposition de clavier erronée : le code est à usage unique, et un code de secours est retiré dès qu'il est accepté.

## 4. Codes de secours [principe DÉCIDÉ ; format PROPOSÉ]
Ils couvrent la perte de l'heure et la perte du terminal TOTP. La RFC 6238 ne les définit pas, mais c'est la pratique standard.
- **Principe [DÉCIDÉ]** :
  - **10 codes à usage unique**, générés par l'appliance à l'enrôlement (ADR-0026), affichés une seule fois, à conserver hors ligne (coffre, gestionnaire de mots de passe de l'organisation) ;
  - un code de secours **remplace le TOTP, jamais le mot de passe** ;
  - chaque usage est **journalisé et alerté** ; l'écran indique le nombre de codes restants et demande un nouveau jeu après usage.
- **Stockage [PROPOSÉ]** : empreinte salée **Argon2id** (OpenSSL ≥ 3.2), jamais le code en clair. Les codes sont ainsi mieux protégés que la graine TOTP (B25).
- **Format insensible à la disposition du clavier [PROPOSÉ]** :
  - **16 lettres minuscules**, tirées d'un alphabet de 17 lettres placées au même endroit en AZERTY, QWERTY et QWERTZ : `b c d e f g h j k n p r s t u v x`, soit environ 65 bits ;
  - sont exclus `a q z w m y` (position différente selon la disposition), `i l o` (confusion visuelle), les chiffres (Maj en AZERTY) et le tiret (position différente) ;
  - affichage par groupes de 4 séparés par des espaces, par exemple `kdrt bpvn sefh cxju` ; à la saisie, les espaces et la casse sont ignorés ;
  - les codes sont courts : l'absence de copier-coller (noVNC, KVM) n'est pas gênante.
- **Mise en œuvre Flex (2026-12-13)** : `cloison-totp enroll` affiche les 10 codes après l'activation du TOTP, `cloison-totp recovery` en génère un nouveau jeu (l'ancien est invalidé). Empreintes Argon2id (OpenSSL 3.5 de la base) : 19 Mio, 2 passes, sel de 16 octets, environ 50 ms par empreinte. Un code accepté est retiré avant l'ouverture de session, sous verrou. Le verrouillage (5 échecs, 300 s) est commun au TOTP et aux codes de secours.
- **Validé sur le banc (port série)** : mot de passe + TOTP accepté ; rejeu refusé ; mauvais mot de passe refusé ; code de secours accepté en majuscules et avec espaces, puis refusé au second usage ; horloge décalée de 10 min : TOTP refusé, code de secours accepté ; sans graine ni code : refusé. Chaque usage d'un code de secours est journalisé (`LOG_ALERT`) et s'affiche sur la console.

## 5. Perte ou dérive de l'heure [PROPOSÉ]
- **Cas courant** : dérive lente quand NTP tombe. Chez Scaleway, OVHcloud et Proxmox, la VM reprend l'horloge de l'hôte au démarrage, et la fenêtre de ±1 période tient plusieurs jours. **La fenêtre n'est pas élargie en permanence.**
- **Recalage par deux codes consécutifs (optionnel)** :
  - l'opérateur saisit deux codes TOTP successifs ; le module les cherche sur une fenêtre large (±24 h) ;
  - s'ils correspondent tous les deux au même décalage, la connexion est acceptée et le décalage est mémorisé et journalisé ;
  - la probabilité d'un faux succès est de l'ordre de 10⁻⁹ par tentative, et le verrouillage après 5 échecs s'applique ;
  - le recours ultime reste le code de secours.

## 6. Tolérance AZERTY pour les chiffres du TOTP [PROPOSÉ, à tester]
- Quand la console attend du QWERTY et que l'utilisateur tape en AZERTY sans Maj, la rangée des chiffres produit `&é"'(-è_çà`. Le module accepterait ces caractères comme `1234567890`.
- La correspondance est exacte, un caractère pour un chiffre : la sécurité du code ne change pas.
- À tester avant d'adopter : encodage des accents sur la console FreeBSD (`vt`, UTF-8) via noVNC (Scaleway, OVHcloud), la console Proxmox et le port série.

## Questions ouvertes
- ~~**Brise-glace en Locked** (B27)~~ → **tranché** le 2026-12-20 : la console reste ouverte en Locked au compte local + TOTP, mais elle ne donne que le menu de la console fermée (ADR-0017), sans shell ni accès root ; le shell `doas` limité n'existe qu'en Flex (ADR-0016, ADR-0010).
- Disponibilité et comportement des consoles des fournisseurs : port série, noVNC, disposition clavier (B28).

## Conséquences
- **ADR-0027** : §§ 1–6 remplacés ; § 7 (module TOTP) conservé et réaffecté à la console.
- **ADR-0028** : les politiques d'accès restent valables pour l'API, la CLI, l'IHM et la console. La partie certificats SSH (§ 4) est caduque ; ses garde-fous (validité courte, identité distincte, approbation humaine) restent à reprendre pour les jetons de l'API.
- **ADR-0010, ADR-0018** : lignes SSH mises à jour.
- **Propositions** : A25, A26 et A28 caduques ; B24 (signatures SSH post-quantiques) sans objet.
- **Dépôt `build`** : `finalize` retire sshd de l'image ; `ssh_totp` limité au banc ; brancher `pam_cloison_totp` sur `login` ; générer les codes de secours dans `cloison-totp`.

## Révision du 2026-12-27 : enrôlement TOTP à la console (porteur)
DÉCIDÉ (2026-12-27, porteur).

1. **SHA-256 seul à l'enrôlement** : `cloison-totp` ne propose plus SHA-512. Le code est tronqué à 6 chiffres : SHA-512 n'apporte rien à la sécurité, la protection tient au secret de 256 bits et au refus du rejeu ; il allongeait le QR code au-delà de 80 × 24. `pam_cloison_totp` vérifie toujours une graine SHA-512 déjà enrôlée.
2. **QR code en couleurs ANSI imposées** : rendu par défaut en demi-blocs Unicode avec couleurs imposées (équivalent du mode `ANSIUTF8` de `qrencode`, réécrit sans dépendance), modules sombres sur fond noir, clairs en blanc vif, marge claire comprise. Il se lit quel que soit le thème du terminal et tient en 45 × 23 sur une console 80 × 24. Recours : grands blocs ANSI sans Unicode si l'écran est assez grand, puis la graine en base32.
3. **Libellé du QR code** : `CloisonOS:<compte>@<nom d'hôte court>`, jamais le FQDN ; il distingue les appliances dans l'application d'authentification.
4. **SHA-256 maintenu malgré les applications qui l'ignorent** (DÉCIDÉ, 2026-12-27, porteur) : Microsoft Authenticator et Google Authenticator ignorent le paramètre `algorithm=SHA256` et calculent en SHA-1 ; leurs codes sont refusés (constaté en démonstration sur le banc). Le parcours le dit avant le QR code et rappelle de vérifier l'application après trois codes refusés.
5. **Applications compatibles** (liste non exhaustive, état 01/2027) : Aegis, Stratum, Bitwarden, Proton, Yubico Authenticator, FreeOTP. Yubico Authenticator garde la graine sur une clé dotée de l'application OATH (série YubiKey 5, par exemple) ; les clés FIDO2 seules, dont la série YubiKey Bio, ne gardent pas de graine TOTP (constaté par le porteur). À reprendre dans la base de connaissances publique, avec la liste des applications qui ne conviennent pas. Le TOTP n'est pas rangé dans le même coffre que la phrase de passe (deux facteurs distincts).
