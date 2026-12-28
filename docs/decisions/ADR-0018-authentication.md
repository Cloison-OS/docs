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
| Session de l'interface web : même route que la CLI, transport `cookie` (`__Host-cloison-session`, `Secure`, `HttpOnly`, `SameSite=Strict`, durée de la session), jeton anti-CSRF dérivé du jeton de session ; jeton Bearer inchangé ([référentiel des routes](../architecture/api-routes.md), § 6.1) | DÉCIDÉ (2026-12-27, porteur, A33) |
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

## Mise en œuvre du 2026-12-27 : compte initial à la console (cloisonos#17, B29)
Choix de mise en œuvre, **DÉCIDÉ** (2026-12-27, porteur) :
1. **Nom du compte initial** : `cloisonos` par défaut (comme `vyos` sur VyOS), réglable (`cloison-console -account`, commande de `/etc/ttys`). Écartés : `cloison-init` (nom de l'outil d'initialisation), `admin` et `root` (attendus par les robots), `cloison-admin` (groupe de l'API, dont ce compte n'est jamais membre).
2. **Phrase de passe : saisie acceptée avec ou sans les espaces d'origine** (**DÉCIDÉ**, 2026-12-27, demande du porteur, helpers#16 ; remplace « à saisir sans espaces ») : les 6 groupes de 5 lettres ne servent qu'à la lecture ; le compte a pour phrase les 30 lettres, et seul leur hachage est enregistré. Règle :
   - **forme exacte** : une saisie de 6 groupes de 5 lettres de l'alphabet B29, séparés par un espace simple, rien avant ni après, est ramenée aux 30 lettres ; toute autre saisie (tabulation, double espace, majuscules, autre alphabet, 29 ou 31 lettres) passe inchangée et n'équivaut donc pas à la phrase ;
   - **normalisation par le module** `pam_cloison_passphrase` (dépôt helpers), en tête des piles `login` (console) et `cloison-api` (`cloison-authd`), avant `pam_unix` (`use_first_pass`) ; il ne décide jamais, ne journalise pas la saisie, et ne change ni l'invite ni l'ordre des invites ;
   - **hachage des 30 lettres** inchangé : aucun compte à modifier, entropie inchangée ;
   - la confirmation de la phrase dans le parcours de `cloison-console` applique la même règle.
3. **État « non initialisé »** : un marqueur, `/var/db/cloison-console/initialized` (root, `0644`, sans secret), posé d'un seul coup **en dernier** par la console, après le compte (créé verrouillé), le TOTP vérifié et les codes de secours affichés. Absent : la console rejoue le parcours, après avoir retiré un compte initial resté d'un parcours interrompu. Douteux : la console reste à la connexion, l'API reste fermée. Remise usine : effacer le marqueur.
4. **API fermée** : `cloison-apid` démarre (sa mini-PKI comprise) mais répond `503 not_initialized` à toute requête jusqu'au marqueur, plutôt que de ne pas démarrer : pas d'orchestration des services par la console, état visible de l'extérieur (essais automatisés), contrôles de la préparation inchangés ([référentiel des routes](../architecture/api-routes.md), § 7).
5. **Lancement sur la console** : `cloison-console` remplace getty dans `/etc/ttys` (série et vidéo) et lui passe la main une fois l'appliance initialisée ; plutôt qu'un script rc, qui bloquerait le démarrage sur une seule console.
6. **Shell du compte initial** : un premier menu minimal (État, Quitter), sans shell, Flex comme Locked ; chaque session est une alerte. L'entrée `doas` limitée de Flex (ADR-0016) et la création d'un compte d'administration (cloisonos#23) viennent avec la console fermée.
7. **Journal série de l'hyperviseur** : il garde ce qui s'affiche sur la console série (phrase, graine, codes) ; l'écran d'accueil le signale. Rien de plus, pour ne pas gêner les fournisseurs qui n'offrent qu'une console série.
8. **Rotation forcée du compte initial** : avec la console fermée (cloisonos#23).


## Mise en œuvre du 2026-12-27 : compte d'administration créé à la console (cloisonos#23)
Le compte initial étant refusé à l'API (A13), le menu du compte initial reçoit l'entrée « Créer un compte d'administration », seule écriture du squelette (MVP Flex, J0). Choix de mise en œuvre :
1. **Parcours** (mis en œuvre) : celui du compte initial (phrase B29, TOTP vérifié, codes de secours, compte créé verrouillé et déverrouillé en dernier, rien d'à moitié créé). Plusieurs comptes possibles ; ni suppression, ni verrouillage, ni rotation dans ce lot (console fermée, #12).
2. **Groupes et shell** : DÉCIDÉ (2026-12-27, porteur). Membre de `cloison-admin` et de son groupe seulement (ni `wheel` ni `operator`), shell `/usr/sbin/nologin`, répertoire `/var/empty` : le compte sert à l'API, à la CLI et au web ; la console reste au compte initial (brise-glace, ADR-0029). Un compte d'administration ne peut donc pas ouvrir de session à la console.
3. **Noms** : DÉCIDÉ (2026-12-27, porteur). Règles de nom des objets (31 caractères au plus, minuscules, chiffres, `-`, `_`, commence par une lettre) ; refusés : `root`, `toor`, `admin`, `administrator` (attendus par les robots, comme au point 1 de la mise en œuvre précédente), le compte initial, tout nom commençant par `cloison`, tout compte ou groupe existant.
4. **Élévation en Flex** : DÉCIDÉ (2026-12-27, porteur), pour le MVP. Le menu tourne sous le compte initial, sans privilège ; l'entrée relance `cloison-console admin` en root par une règle doas limitée à cette commande et à ce compte (`permit nopass cloisonos as root cmd /usr/local/libexec/cloison-console args admin`, rôle `console` du dépôt build). Le menu étant le shell du compte, aucune autre commande n'atteint doas, qui journalise chaque usage. La session root vérifie elle-même la console, l'initialisation et le nom de connexion de la session (`getlogin(2)`, posé par login(1), inchangé par doas). Pas de nouveau mot de passe demandé : la session console est déjà authentifiée par phrase et TOTP.
5. **Élévation en Locked** : DÉCIDÉ (2026-12-27, porteur) : pas de doas ; un petit service root dédié, joint par socket local sur le modèle de `cloison-authd`, conçu avec la console fermée (cloisonos#12), hors MVP (cloisonos#63).
6. **Règle doas et cloud-init** : DÉCIDÉ (2026-12-27, porteur) : `cloison-init` refuse `write_files` sur les chemins sensibles (`doas.conf`, `pam.d`, `ttys`…) ; le banc pose sa propre règle doas par Ansible (cloisonos#62).

## Révision du 2026-12-27 : CLI, profils d'appliance (porteur, cloisonos#64)
Constat du porteur en démonstration sur le banc : après `cloison login`, chaque commande redemandait `-api` (et `-server-name`, voire `-fingerprint`), car le jeton et la racine étaient rangés par adresse d'API, sans appliance courante. Complète la révision du 2026-12-26 ; les emplacements par système (point 1), `logout` hors ligne (point 2) et la racine épinglée (point 3) sont inchangés.

**DÉCIDÉ** (2026-12-27, porteur) :
1. **Terme** : **profil** (`cloison profile`) ; un profil désigne une appliance. À distinguer du profil de pair (ADR-0008) et des profils du client nomade (ADR-0033).
2. **Création automatique** : au premier `cloison login` réussi avec `-api` et `-fingerprint` (ou `-ca`), la CLI crée le profil, nommé d'après l'appliance (nom vérifié dans le certificat de l'API), en fait le profil courant, et le dit.
3. **Compte par défaut** gardé dans le profil (ce n'est pas un secret) : `login` ne le redemande plus.

**Mise en œuvre**, **DÉCIDÉ** (2026-12-27, porteur, choix de cloisonos#64) :
1. **Contenu** : adresse de l'API (`hôte:port`), nom vérifié, empreinte SHA-256 de la racine (forme de la console), compte par défaut. **Aucun secret**, ni jeton.
2. **Fichier** : `profiles.json` dans le répertoire des sessions (emplacements de la révision du 2026-12-26, point 1), en 0600, écriture atomique, bibliothèque standard seule. Format versionné (`version: 1`), lecture stricte (champ inconnu, version, nom invalide, profil courant inconnu : refus). Un fichier illisible, invalide ou aux droits trop larges est refusé, **jamais remplacé d'office** (c'est la configuration de l'utilisateur), et aucune connexion n'est tentée. Exemple :
   ```json
   {"version": 1, "current": "demo0",
    "profiles": {"demo0": {"api": "10.0.3.15:443", "server_name": "10.0.3.15", "fingerprint": "AA:BB:…", "user": "alice"}}}
   ```
3. **Rangement par profil** : session et racine dans `profiles/<nom>/` (0700), avec les mêmes clés qu'avant (racine, adresse, nom vérifié) : un jeton n'est toujours rendu qu'à l'API qui l'a émis. Les répertoires parents sont contrôlés comme celui du profil.
4. **Priorité**, réglage par réglage : options > variables d'environnement > profil choisi (`-profile`, puis `CLOISON_PROFILE`) > profil courant. Une adresse donnée (`-api` ou `CLOISON_API`) désigne le profil qui la porte (plusieurs : le profil courant s'il en est, sinon `-profile` exigé) ; aucun : premier contact. Un profil choisi avec l'adresse ou le nom vérifié d'une autre API est refusé.
5. **Nom du profil** : le nom vérifié s'il n'est pas une adresse, sinon le premier nom DNS du certificat de l'API hors `cloison.internal` (l'image y inscrit le nom d'hôte de l'appliance) ; premier label, règle des noms d'objets (31 caractères, minuscules, chiffres, `-`, `_`, commence par une lettre) ; `appliance` à défaut ; suffixe `-2`, `-3`… si le nom est pris. Les noms de périphériques de Windows (`con`, `nul`, `com1`…) sont refusés sur tous les systèmes.
6. **Création** aussi à la première commande qui ouvre une session (`whoami`, `status` sans jeton gardé), comme `login` ; un contact refusé ne crée rien.
7. **Compte par défaut** : celui du premier login réussi (ou saisi au premier login d'un profil qui n'en a pas). `-user` en prend un autre pour une commande sans changer le profil ; `cloison profile set <nom> -user …` le change.
8. **Commandes** : `profile add` (sans connexion ; devient courant s'il n'y en a pas), **`profile set`** (ajoutée aux cinq commandes du ticket, pour modifier un profil), `list`, `show` (`-json` sans jeton), `use`, `rm`.
9. **Empreinte** : celle du profil vaut comme une racine enregistrée ; une autre ancre donnée est refusée, comme avant. `profile set -fingerprint` ne la change pas : `cloison -profile <nom> forget-root` d'abord, qui oublie racine et session locale et garde le profil sans empreinte. Changer l'adresse ou le nom vérifié par `profile set` garde la racine (elle désigne l'appliance) et supprime la session locale, liée à l'ancienne adresse (non révoquée, elle expire d'elle-même).
10. **`profile rm`** : révoque la session si l'appliance est joignable, puis efface le jeton dans tous les cas, la racine et le profil ; une révocation impossible est signalée (code de sortie 1), comme pour `logout`. Supprimer le profil courant laisse sans profil courant.
11. **Reprise de l'existant** : racine et session rangées par adresse avant les profils sont reprises dans le profil au premier usage (la commande suivante avec `-api` crée le profil sans redemander l'empreinte ni rouvrir de session), ou par `profile add` ; jamais une racine qui diffère de l'empreinte donnée.
12. **Écritures concurrentes** : le fichier est relu avant chaque modification ; deux CLI lancées au même instant peuvent perdre une modification (la dernière écrite l'emporte), sans fichier abîmé (écriture atomique).

## Révision du 2026-12-28 : authentification de Terraform/OpenTofu et d'Ansible (porteur)
DÉCIDÉ (2026-12-28, porteur). Le certificat n'est pas le seul mode : il identifie une machine, alors qu'une exécution depuis le poste d'un opérateur doit être faite, et auditée, à son nom.

| Usage | Authentification | Calendrier |
|---|---|---|
| Opérateur sur son poste | **session de la CLI** (`cloison login`, compte et TOTP) | MVP (J4b) |
| Automatisation permanente | compte de service, certificat mTLS de 24 h renouvelé (ADR-0026) | MVP (J4b) |
| Pipeline CI éphémère | jeton OIDC de la plateforme, sans secret stocké | après le MVP (A15) |
| Opérateur avec le SSO de l'entreprise | OIDC à la place du compte local et du TOTP | avec le SSO |

1. Le provider et la collection utilisent le **profil courant** de la CLI, ou celui qu'on leur désigne : adresse, racine épinglée, jeton. Sans la CLI : variables d'environnement.
2. **60 min au plus**, sans renouvellement ; l'opérateur demande la durée à la connexion. **Deux réglages de l'exploitant** : la durée par défaut (15 min) et le maximum accordé (60 min), qu'il peut abaisser mais jamais relever au-delà de 60 min. Une demande au-dessus du maximum est refusée, jamais raccourcie en silence (PROPOSÉ). Le provider et la collection **vérifient le temps restant avant de commencer** et préviennent s'il est court. Au-delà, c'est l'affaire d'un compte de service.
3. **Écartés** : phrase de passe ou code TOTP dans la configuration de Terraform ou d'Ansible, jeton permanent. Aucun secret dans les fichiers, l'état ou les playbooks.
4. PROPOSÉ : la CLI fournit les identifiants par une commande, plutôt que chaque outil lise ses fichiers (cloisonos#78).
