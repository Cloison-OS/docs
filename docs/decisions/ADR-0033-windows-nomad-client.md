# ADR-0033 — Client nomade Windows : cœur strongSwan, Wintun, interface légère

- **Statut** : architecture (piste « strongSwan ») et authentification par certificat pour démarrer **DÉCIDÉ** (2026-12-21, porteur) ; réalisation et estimation **PROPOSÉ** ; interface et distribution, phase zéro et cible v1, **DÉCIDÉ** (2026-12-22, porteur), mécanisme de signature de l'archive **PROPOSÉ** ; méthode d'authentification cible **OUVERT** (seconde partie) ; **révision du 2026-12-23** (nom « CloisonOS VPN », interface de phase zéro, profils, DNS du tunnel, performances) **DÉCIDÉ**, réalisations validées en VM par le porteur ; méthode cible (certificat à clé non exportable puis TOTP en EAP-GTC par PAM local) et règles anti-Evil Twin **DÉCIDÉ** (2026-12-27, porteur)
- **Liens** : [ADR-0019](ADR-0019-remote-access-vpn.md) (VPN nomade, exigences du client), [ADR-0009](ADR-0009-crypto-policy.md) (RFC 7427, méthode 1 refusée), [ADR-0018](ADR-0018-authentication.md) (authentification), [ADR-0026](ADR-0026-secret-generation-mini-pki.md) (mini-PKI), [ADR-0022](ADR-0022-tooling-names.md) (noms), [étude strongSwan / Libreswan](../history/2026-12-21-ikev2-strongswan-libreswan.md)

## Contexte
Un client nomade doit réunir trois capacités (ADR-0019) :
- signature RFC 7427 en SHA-2 ;
- IKEv2 sur TCP (RFC 9329), ou UDP, au choix explicite ;
- mode configuration avec au moins l'adresse, le masque et le DNS.

Aucun client identifié ne les réunit :
- les clients natifs ne font pas de TCP ;
- FortiClient VPN gratuit ne signe qu'en méthode 1, SHA-1 (banc Cloison-OS/lab#2, ADR-0009).

Pistes étudiées :

| Piste | Effort estimé | Retenue |
|---|---|---|
| 1. Client entièrement nouveau (IKEv2, ESP en espace utilisateur, interface) | 12 à 18 personnes-mois, puis environ une personne à plein temps en maintenance | non |
| **2. Cœur strongSwan, Wintun, interface légère** | **4 à 7 personnes-mois** (détail ci-dessous) | **oui** |
| 3. Client commercial | quelques semaines de banc | non (choix du porteur) |

## Décision (DÉCIDÉ 2026-12-21)
1. **Le client Windows repose sur le cœur de strongSwan** (charon, en service Windows), et non sur le client IKEv2 natif de Windows (IKEEXT).
   - Le cœur est éprouvé : RFC 7427, EAP, authentification multiple RFC 4739, mode configuration.
   - C'est le même cœur que le serveur `cloison-ikev2d` (ADR-0019) : correctifs, veille et interopérabilité sont mutualisés.
2. **ESP en espace utilisateur avec Wintun**, la carte réseau virtuelle signée du projet WireGuard. Windows, comme FreeBSD, ne sait pas mettre l'ESP dans TCP. Le module ESP en espace utilisateur de strongSwan (`kernel-libipsec`, déjà utilisé par son application Android) et Wintun portent les deux transports, sans pilote noyau à écrire ni à faire signer.
3. **Interface graphique légère** : icône de la barre des tâches, import du profil, connexion et déconnexion, état et journaux. Elle pilote le service par VICI.
4. **Authentification, première étape : certificat seul**, en signature RFC 7427 SHA-256 ou plus, clé non exportable. C'est la méthode déjà éprouvée, qui permet de démarrer vite. La méthode cible fait l'objet d'une seconde partie.

## Réalisation (PROPOSÉ)
- **Transport TCP** : réutiliser **`cloison-ikev2-tcpd`** (Rust, Cloison-OS/helpers#5) **en mode client**, en relais local. charon parle UDP en local au relais, qui transporte l'IKE et l'ESP en TCP (RFC 9329) jusqu'à la passerelle. C'est le même code que côté serveur, sans correctif dans charon, et le financement de la RFC 9329 dans strongSwan n'est plus nécessaire pour le client.
- **Clé du certificat** : strongSwan sait utiliser une carte à puce par PKCS#11. Pour une clé non exportable du magasin Windows, il faut **un module d'accès aux clés du magasin (API CNG) à écrire**. C'est le principal développement propre au client.
- **Interface** : processus séparé du service, sans privilège. Phase zéro en PowerShell avec WPF, v1 compilée, langage à arrêter (Rust de préférence, cohérent avec la chaîne de compilation) : voir « Interface et distribution » ci-dessous.
- **Livraison** :
  - installeur MSI signé (certificat de signature de code) ;
  - déploiement par GPO ou Intune ;
  - import de profil sans secret ;
  - mises à jour signées.
- **Nom** : selon la règle de l'ADR-0022, à arrêter, par exemple `cloison-nomade`.

### Estimation grossière (une équipe expérimentée)

| Lot | Personnes-mois |
|---|---|
| charon sous Windows, ESP en espace utilisateur, Wintun | 1,5 à 2,5 |
| Module d'accès aux clés du magasin Windows (CNG) | 1 à 1,5 |
| Relais TCP en mode client (réutilisation de `cloison-ikev2-tcpd`) | 0,5 à 1 |
| Interface légère | 1 à 1,5 |
| Installeur, signature, déploiement, mises à jour | 0,5 à 1 |
| Tests, interopérabilité, durcissement | 1 |
| **Total** | **environ 4 à 7** (à affiner après un prototype) |

À ajouter : un audit de sécurité externe (30 à 60 k€) et un certificat de signature de code.

## Interface et distribution : phase zéro, puis v1 (DÉCIDÉ 2026-12-22)

### Phase zéro : interface de démarrage, pour aller vite (Cloison-OS/client-windows#4)
1. **PowerShell 5.1 avec WPF et XAML**, intégrés à Windows 10 et 11 : aucun environnement d'exécution à installer. Fenêtres en XAML, logique en PowerShell, sur le modèle de Win11Debloat (MIT). Le code de l'interface se lit sans outil.
2. **Processus sans privilège**, distinct du service. Pilotage par `swanctl.exe` en phase zéro.
3. **Installation sous `Program Files\CloisonOS\`**, modifiable par un administrateur seulement. Le service et Wintun sont installés une fois, avec élévation.
4. **Téléchargement depuis les versions GitHub du dépôt, signature vérifiée avant toute installation.** Rien n'est exécuté avant cette vérification ; un fichier dont la signature est absente ou invalide est refusé. Deux formats, et deux seulement, dès la version v0.0.1 (voir ci-dessous) : **`.msi`** (recommandé) et **`.zip`**.

**Écarté** : le lancement `irm | iex` et l'exécution depuis `$env:TEMP`.
- Aucune vérification d'intégrité ; confiance accordée au DNS et à l'hébergeur au moment de l'exécution.
- `TEMP` est modifiable par l'utilisateur : un binaire lancé avec élévation depuis ce dossier peut être remplacé, d'où une élévation de privilège locale.
- Un service système et un pilote réseau ne s'exécutent pas « en temporaire ».
- Les EDR et AppLocker/WDAC bloquent ou signalent ce mode de lancement.

**Mécanisme de signature (PROPOSÉ)** :
- Chaque version publie l'archive, un fichier `SHA256SUMS` et sa **signature détachée CMS** (`SHA256SUMS.p7s`), en ECDSA P-384 et SHA-384 (ADR-0009, ADR-0027).
- La clé de signature des versions est dédiée, conservée hors ligne (KeePass, ADR-0026), jamais dans la CI ni sur GitHub.
- La vérification n'utilise que Windows : PowerShell et la classe .NET `SignedCms`, avec **l'empreinte du certificat de signature épinglée**, publiée dans le README du dépôt, sur le site et dans la documentation (plusieurs canaux).
- L'attestation de provenance GitHub (Sigstore) peut s'y ajouter, en second contrôle, sans la remplacer.
- Dès qu'un certificat de signature de code est disponible, le `.msi`, les binaires et les scripts `.ps1` sont aussi signés Authenticode (compatibles avec la politique `AllSigned`), et l'installeur vérifie chaque fichier avant de le copier.

**Version v0.0.1, construite par la CI GitHub (DÉCIDÉ 2026-12-22 ; déroulé PROPOSÉ, Cloison-OS/client-windows#6)** :
- **`.msi` simple**, recommandé : fichiers sous `Program Files\CloisonOS\`, service `charon-svc`, raccourci de l'interface, désinstallation propre. Le service Windows Installer installe lui-même, sans exécution depuis un dossier de l'utilisateur. Wintun n'a pas de pilote à installer à part : `wintun.dll` l'embarque et l'installe à la création de la carte, faite par le service.
- **`.zip`**, même contenu : après la vérification de la signature, le script d'installation copie d'abord le contenu sous `Program Files\CloisonOS\`, y revérifie les empreintes, puis seulement installe le service. Rien n'est exécuté avec élévation depuis le dossier d'extraction.
- La CI construit (chaînes figées, actions épinglées, attestation de provenance) et publie une version **brouillon, non signée**. Le porteur compare les empreintes à une seconde construction, signe hors ligne (Authenticode si le certificat est disponible, `SHA256SUMS` et `SHA256SUMS.p7s` couvrant les deux fichiers), puis publie. La clé ne passe jamais par la CI.
- Sans certificat de signature de code, le `.msi` n'est couvert que par la signature CMS, et Windows affiche « Éditeur inconnu » : le certificat est le préalable à traiter.

**Écarté** : l'archive auto-extractible (SFX) de 7-Zip, même signée.
- Le module d'installation extrait dans `%TEMP%` puis y exécute le programme avec élévation : c'est le risque déjà écarté plus haut.
- Il ajoute un exécutable de démarrage et un décompresseur tiers, non compilés par le projet.
- Il n'apporte rien que le `.msi` signé n'apporte (signature vérifiée par Windows, un seul fichier), et ne mène pas à la cible (GPO, Intune, retour arrière, désinstallation).

**Limites connues de la phase zéro**, portées par la v1 :
- WPF ne fonctionne pas en Constrained Language Mode (postes sous WDAC) ;
- VICI écoute en TCP local sans authentification.

### Cible v1 (Cloison-OS/client-windows#5)
- Interface **compilée et signée** (Rust de préférence), utilisable sur les postes gérés (AppLocker/WDAC, SmartScreen).
- Pilotage du service par **tube nommé avec ACL**, à la place de VICI en TCP local.
- **Installeur MSI complet**, à partir du MSI simple de la v0.0.1 : signé Authenticode, builds reproductibles, déploiement silencieux par GPO ou Intune, profils poussés par l'administrateur, mises à jour signées et vérifiées avant installation.

## Risques
- **Portage Windows de strongSwan** : moins répandu que sous Linux et BSD. La maturité de `kernel-libipsec` et de l'intégration réseau sous Windows est à valider par un prototype.
- **Débit** : l'ESP en espace utilisateur, et le TCP dans TCP en mode TCP, le limitent. C'est acceptable pour un accès nomade, à mesurer.
- **Licences** :
  - strongSwan est sous GPLv2 : le client qui l'embarque est distribué sous GPLv2, ou sous licence commerciale de l'éditeur ;
  - l'interface, processus séparé qui communique par VICI, peut rester sous BSD-2-Clause, sous réserve d'une vérification juridique ;
  - Wintun est redistribuable selon sa propre licence, à condition de n'utiliser que l'API de `wintun.h` ; sa DLL, chargée dans le processus de strongSwan, demande aussi l'accord des titulaires de strongSwan ([ADR-0024](ADR-0024-licence-bsd-2-clause.md), révision du 2026-12-28).
- **Postes gérés** : contrôle d'application, SmartScreen et antivirus, d'où une signature de code et une réputation à établir.

## Révision du 2026-12-23 : CloisonOS VPN, interface, profils, DNS (DÉCIDÉ, porteur)
Décisions prises pendant les essais de la v0.0.1 dans la VM Hyper-V du banc, face à la passerelle `ike0` (Cloison-OS/lab#6 à #8). Les réalisations correspondantes sont essayées et validées par le porteur : Cloison-OS/client-windows#11 et #13 à #18.

1. **Nom du produit : « CloisonOS VPN »**, avec « Accès nomade » en sous-titre de l'interface.
   - Il remplace « CloisonOS accès nomade » partout : raccourci, « Applications installées », nom affiché du service, notifications.
   - L'identifiant technique du service reste `cloison-nomade` (ADR-0022).
   - « Cloison VPN » seul et « by CloisonOS » ont été écartés : le nom complet garde la marque déposée (ADR-0023) et dit ce que fait l'application.
2. **Interface de phase zéro refondue** d'après une maquette validée. L'objectif est l'effet en démonstration, sur le modèle de Win11Debloat, sans changer la mécanique.
   - **Disposition** : navigation à gauche (Connexion, Détails et journal, Paramètres, À propos et licences) et carte d'état animée.
   - **Résumé des étapes** : passerelle jointe, authentification, adresse attribuée, DNS appliqué, tunnel établi. Le journal complet est dans un onglet dédié.
   - **Thème** : clair ou sombre, aux couleurs de la marque. « Système » est la valeur par défaut, qui suit Windows ; le choix manuel se fait dans les Paramètres.
   - **Paramètres**, propres à l'utilisateur. Ils regroupent tout ce qui est réglable : thème, effet de la croix, notifications, journal affiché, icône toujours visible près de l'horloge.
   - **Lancement sans console** : `conhost.exe --headless`, car le Terminal Windows ignore `-WindowStyle Hidden`.
   - **Zone de notification** : icône simplifiée du kit de marque, avec une pastille d'état.
   - **Une seule instance par session.**
3. **Profils : importés et supprimés depuis l'interface**, avec élévation (UAC) et sans console.
   - Les profils sont **fournis par la passerelle**. L'interface ne permet ni de créer ni de modifier les paramètres de sécurité (passerelle, identités, suites), conformément à la doctrine « zéro improvisation ».
   - Seul le **nom affiché**, champ facultatif `label` (64 caractères), est libre. `name` reste l'identifiant technique (`[a-z0-9-]`, 31 caractères) : le point est un séparateur dans `swanctl.conf`.
4. **DNS du tunnel appliqué par le service**, en LocalSystem, grâce au correctif strongSwan `0004-windows-dns`, sans privilège pour l'interface.
   - Serveurs DNS et suffixe posés **sur l'interface Wintun**.
   - **Règles NRPT** par domaine : c'est un **DNS partagé**, où seuls les domaines envoyés par la passerelle passent par le tunnel.
   - Tout est retiré à la déconnexion.
   - Le DNS complet, où toutes les requêtes passent par le tunnel, viendra avec le tunnel complet.
5. **Zone DNS par défaut embarquée : `cloison.internal`**, avec `icmp.cloison.internal` qui désigne la sonde `203.0.113.254` (ADR-0006).
   - `.internal` est réservé par l'ICANN aux usages privés.
   - **`.local` est rejeté** : il est réservé à mDNS (RFC 6762), et les systèmes l'envoient en multicast, non au DNS du tunnel.
   - Les essais simulent la zone d'un client par `client.test` (RFC 2606).
6. **Performances** : la cible est **20 à 100 Mbit/s** pour les usages courants et les gros besoins applicatifs, **1 Gbit/s au plus**.
   - Mesuré : environ 77 Mbit/s en réception, 114 Mbit/s en envoi, 3 à 4 ms de latence. Le facteur limitant est charon sous Windows (libipsec en espace utilisateur), ni le chiffrement ni le relais.
   - **Aucun correctif de performance de strongSwan pour l'instant.** Les limites sont documentées comme natives dans les « Limites connues » du client, et le seront dans la future base de connaissances du site.
7. **Licences visibles** dans l'interface : page « À propos et licences » en accordéon, une licence dépliée à la fois, toutes repliées au départ, avec un lien vers les sources de la version (GPLv2 de strongSwan).
   - Le titulaire du droit d'auteur du client, nommé dans `LICENSE`, est celui choisi par le porteur.

**Effets sur la mise à jour et l'installation** (constats du banc, corrigés) :
- le MSI met à jour en place : l'ancienne version est retirée après l'installation de la nouvelle ;
- le MSI ne redémarre jamais le poste de lui-même (`REBOOT=ReallySuppress`) ;
- le raccourci porte l'icône CloisonOS.

## Seconde partie : méthode d'authentification cible (tranchée le 2026-12-27, voir la révision en fin de document)
Le certificat seul ne constitue qu'un facteur (possession). Options à arbitrer :
1. **Certificat sur carte à puce ou clé PIV, avec code PIN.** Deux facteurs, sans infrastructure de plus.
2. **Certificat puis EAP avec TOTP** (RFC 4739), par RADIUS. C'est la cible proposée dans l'ADR-0019.
3. **Certificat de courte durée** délivré par la mini-PKI (ADR-0026) après une connexion forte (OIDC avec passkey ou TOTP), avec une clé générée dans la puce TPM du poste. C'est résistant à l'hameçonnage, sans saisie à chaque connexion.

Écartés : mot de passe seul ; EAP-MSCHAPv2 (MD4, DES, ADR-0009).

## Révision du 2026-12-27 : méthode d'authentification cible et anti-Evil Twin (porteur)
DÉCIDÉ (2026-12-27, porteur ; détail dans ADR-0019, révision du même jour).

1. **Méthode cible** : option 2 retenue sous cette forme : certificat à clé non exportable (TPM ou PIV), puis TOTP en EAP-GTC (RFC 4739), vérifié par la pile PAM locale de l'appliance, **sans RADIUS**. Les options 1 (PIV avec PIN) et 3 (certificat court après OIDC) restent compatibles : la clé PIV porte le certificat de l'option retenue ; l'option 3 est une cible à plus long terme.
2. **Client** : il épingle la racine de l'appliance, l'intermédiaire « services » et l'identité attendue de la passerelle, lus dans le profil (cloisonos#41) ; il refuse toute autre autorité ; il ne propose jamais d'EAP seul ni de PSK ; il demande le code TOTP dans l'interface au moment de l'EAP-GTC.
3. **À vérifier sur le banc** : que la construction de strongSwan du client embarque `eap-gtc` et l'authentification multiple, et que la saisie du code passe par l'interface légère sans l'écrire sur disque.
4. **Calendrier** (DÉCIDÉ, 2026-12-27) : le **MVP Flex garde l'authentification par certificat seul** (décision du 2026-12-21). Le second facteur EAP-GTC et les règles anti-Evil Twin côté client entrent dans un **MVP « 2 »**, préparé après la validation de l'ensemble des premières couches.
