# ADR-0026 — Génération des secrets, contrôle de robustesse, mini-PKI et rôles d'administration des secrets

- **Statut** : principes, contournement par case à cocher, mini-PKI et rôles **DÉCIDÉ** (2026-12-12, porteur) ; paramètres et mise en œuvre **PROPOSÉ** ; limites des fournisseurs **à valider** ; une autorité par population de nomades, interne ou externe, **DÉCIDÉ** (2026-12-31, porteur)
- **Liens** : [ADR-0008](ADR-0008-peer-profiles-cloud-interop.md) (profils de pairs), [ADR-0009](ADR-0009-crypto-policy.md) (crypto ANSSI), [ADR-0010](ADR-0010-release-flavors.md) (Flex/Locked), [ADR-0015](ADR-0015-secrets-management.md) (cloison-secretd), [ADR-0016](ADR-0016-privilege-model.md) (privilèges), [ADR-0018](ADR-0018-authentication.md) (authentification)

## Contexte
Les secrets choisis par un humain sont le maillon faible des intégrations (PSK IPsec, clés BGP, jetons). Le porteur veut qu'aucun secret d'intégration ne soit saisi librement : il est généré par l'appliance, de la façon la plus robuste compatible avec le contexte.

## 1. Génération par défaut [DÉCIDÉ]
- Tout mot de passe ou clé demandé par une intégration est **généré** par un générateur aléatoire embarqué, rattaché au « vault light » (`cloison-secretd`, ADR-0015). L'IHM propose la valeur ; elle ne présente pas de champ de saisie libre.
- Règle identique pour **IHM, API, CLI, provider OpenTofu, collection Ansible** : aucun canal ne contourne le contrôle.
- Une valeur saisie manuellement (mode avancé) est soumise au **contrôle de robustesse** et refusée si elle est trop faible.

## 2. Contournement explicite [DÉCIDÉ]
- Une **case à cocher** « Ignorer le contrôle de robustesse » dans l'IHM, un **booléen** dans l'API (`ignore_strength_check: true`), un **argument** en CLI (`--ignore-strength-check`) et dans OpenTofu/Ansible. Disponible en **Flex et en Locked**.
- [PROPOSÉ] Le contournement ne lève que les règles de **robustesse**, jamais les règles de **format** imposées par le pair (alphabet, longueur, premier caractère) : une valeur incompatible serait refusée par le pair de toute façon.
- [PROPOSÉ] Doctrine « sortir du cadre est possible, jamais invisible » : l'objet porte durablement la mention « secret non conforme » dans l'audit, le rapport BP-028 et la console ; l'action est journalisée avec son auteur.
- [PROPOSÉ] Nom explicite plutôt que `--force`, qui ne dit pas ce qu'il force.
- Cas couvert : une PSK **générée par le pair** (Scaleway Site-to-Site VPN génère la PSK et n'accepte pas de clé personnalisée) est importée par référence (Secret Manager, OpenBao) ou saisie, avec contrôle ou contournement explicite.

## 3. Paramètres du générateur [PROPOSÉ]
- Le générateur tient compte du **profil du pair** (ADR-0008), qui déclare ses contraintes : longueur min./max., alphabet, premier caractère interdit. Le générateur applique leur intersection.
- **PSK IPsec** : alphabet `[A-Za-z0-9]` (seul alphabet accepté partout : AWS limite à alphanumérique, `.` et `_` ; Oracle Cloud refuse `.` et `_` ; Azure refuserait `-` et `~`). **Premier caractère différent de `0`** (exigence AWS ; strongSwan interprète `0x…` en hexadécimal et `0s…` en Base64).
- **Longueur** : **64** par défaut (maximum AWS ; Azure jusqu'à 128) ; réduite par profil si le pair l'exige, avec un plancher de **22** caractères (≥ 128 bits). 32 caractères donnent déjà environ 190 bits ; 64 environ 380 bits.
- [À VALIDER] Limites réelles des équipements tiers courants (pare-feux d'entreprise, routeurs d'entrée de gamme), à porter dans les profils.
- **Contrôle de robustesse** d'une saisie manuelle : longueur minimale, au moins 128 bits estimés d'après l'alphabet effectivement utilisé, rejet des répétitions, suites, mots de dictionnaire et valeurs déjà présentes sur l'appliance.
- **Non-réaffichage** : un secret généré est remis une seule fois, ou transmis directement à `cloison-secretd`/OpenBao ; jamais renvoyé en clair par une lecture d'API. Provider OpenTofu : attributs en écriture seule et valeurs éphémères, ou référence à un chemin OpenBao (pas de secret dans le state).
- **Périmètre** : secrets d'intégration et de machine (PSK IPsec, clés BGP TCP-AO/MD5, jetons d'API, graines TOTP, clés de chiffrement des sauvegardes, comptes de service). Secrets mémorisés par des humains (phrase de passe du compte initial) : générée dans l'alphabet des codes de secours (`bcdefghjknprstuvx`), 6 groupes de 5 lettres, pour être saisie sur n'importe quelle disposition de clavier (DÉCIDÉ 2026-12-20, B29 ; remplace les mots tirés au hasard), même contrôle.

## 4. Mini-PKI interne [DÉCIDÉ ; mise en œuvre PROPOSÉ]
- `cloison-secretd` couvre une **mini-PKI**, indispensable en standalone et au démarrage (avant tout accès à une PKI externe). La cible reste de pouvoir désigner une **PKI externe** : OpenBao ou HashiCorp Vault (moteur PKI), comme pour les secrets.
- L'authentification par **certificat** est préférée à la PSK pour IPsec quand le pair la permet (recommandation ANSSI) ; la PSK générée reste le repli.
- [PROPOSÉ] Usages : TLS de l'IHM et de l'API (`mgmt`) au premier démarrage, IPsec entre appliances CloisonOS (cluster, site à site), mTLS des clients d'automatisation (ADR-0018).
- [PROPOSÉ] Conception : une AC par appliance ou par cluster, **contraintes de noms** (`nameConstraints`) limitant la portée, **certificats de courte durée** plutôt que CRL/OCSP, clés ECDSA P-256/P-384 conformes ADR-0009, clé de l'AC scellée comme les autres secrets (ADR-0015).
- [PROPOSÉ] Certificats publics : **client ACME** (Let's Encrypt ou tout serveur ACME, y compris le point ACME du moteur PKI d'OpenBao) ; la mini-PKI n'émet pas de certificats destinés au public.

## 5. Rôles d'administration des secrets [DÉCIDÉ]
- Rôles dédiés : **Keys Administrators**, **Secrets Administrators**, **Certificates Administrators**.
- Ces rôles ne sont attribués qu'à des **comptes locaux non fédérés**, avec **TOTP embarqué ou passkey** (une compromission du fournisseur d'identité ne donne pas accès aux secrets).
- Le **compte initial** (brise-glace) peut accéder aux secrets du vault.
- [PROPOSÉ] Garde-fous pour le compte initial : accès aux secrets **depuis la console uniquement**, chaque lecture journalisée et signalée par alerte, rotation forcée de sa phrase de passe après usage ; usage normal attendu : créer ou rétablir les comptes des trois rôles, pas lire les secrets au quotidien.
- [DÉCIDÉ 2026-12-12] Le compte initial est soumis au **TOTP, console comprise**, sans exception (ADR-0018 révisé). Enrôlement à la première connexion console et codes de secours à usage unique : PROPOSÉ (ADR-0018). Passkey impossible à la console (pas de FQDN).
- [PROPOSÉ] Séparation des tâches : ces rôles sont distincts des rôles d'administration réseau ; aucun rôle réseau ne lit un secret en clair.

## Conséquences
- `cloison-secretd` : générateur, contrôle de robustesse, mini-PKI, client ACME, connecteurs OpenBao/Vault (secrets et PKI).
- Profils de pairs (ADR-0008) : ajout des contraintes de secrets (longueur, alphabet, premier caractère) et du mode d'authentification préféré.
- Schéma d'API : champs `generate`, `ignore_strength_check`, références de secrets externes ; pas de lecture en clair.

## Révision du 2026-12-25 : arbitrage A23, mini-PKI (porteur)
Elle prime sur le § 4 là où il diffère. Tous les points sont DÉCIDÉ.

1. **Portée** : une autorité par cluster, ou par appliance autonome. Dans un cluster, la clé de l'autorité est scellée sur chaque nœud ; les clients ne font confiance qu'à une seule racine.
2. **Deux niveaux** : une racine de 10 ans, dont la clé scellée ne sert qu'à signer les intermédiaires et leurs listes de révocation ; des intermédiaires de 2 ans, renouvelés automatiquement, qui émettent les certificats. Changer un intermédiaire ne demande pas de redistribuer la racine.
3. **Deux intermédiaires** :
   - **services** : certificats serveurs de l'appliance (API, IKEv2, portail) ;
   - **identités** : certificats clients (nomades VPN, automatisation mTLS, ADR-0018).

   La compromission de l'un ne permet pas d'émettre pour l'autre.
4. **Contraintes de noms critiques** (`nameConstraints`) : l'intermédiaire « services » est limité aux noms DNS et aux adresses de l'appliance (son domaine, `cloison.internal`, plages déclarées) ; l'intermédiaire « identités » exclut tout nom DNS et ne peut donc pas produire de certificat serveur utilisable.
5. **Durées de vie** (remplace « certificats courts plutôt que CRL/OCSP ») :
   - serveurs : 90 jours, renouvellement automatique (certificat de l'API : 7 jours, révision du 2026-12-28, A45) ;
   - automatisation mTLS : 24 heures au plus ;
   - nomades : 1 an, avec une **liste de révocation obligatoire** pour l'intermédiaire « identités », lue localement par charon, pour révoquer sans délai un poste perdu.
6. **Algorithme** : ECDSA P-384 avec SHA-384 seulement, comme pour les dépôts (ADR-0036, révision du 2026-12-24). P-256 seulement si un équipement tiers l'impose.
7. **Confiance de la CLI** : la CLI épingle l'empreinte de la **racine** de l'appliance, affichée à la console, puis vérifie la chaîne et le nom d'hôte par la vérification TLS standard. L'épinglage du certificat de l'API et le contournement de la vérification disparaissent (ADR-0018, révision du 2026-12-24). La racine peut aussi être distribuée dans un profil, comme pour les nomades.
8. **PKI externe**, trois modes :
   1. autonome, par défaut, livré en premier ;
   2. intermédiaires de l'appliance signés par la PKI de l'entreprise (OpenBao, Vault, AD CS), qui fournit alors la racine : prévu dès la conception ;
   3. émission entièrement déléguée au moteur PKI d'OpenBao ou de Vault : cible. **Abandonné** le 2026-12-27 (voir la révision de ce jour).
9. **Certificats publics** par un client ACME (Let's Encrypt ou le point ACME d'OpenBao) ; la mini-PKI n'en émet jamais. Hors du premier lot.
10. **Emplacement** : dans `cloison-secretd`, sans service supplémentaire. Seule l'API demande une émission, par le socket ; les Certificates Administrators en décident.
11. **Dépendance** : le scellement de la clé de l'autorité repose sur A3 (schéma de clés) et A4 (scellement en standalone), à arbitrer avant la mise en œuvre.

## Révision du 2026-12-26 : mise en œuvre du premier lot (porteur, cloisonos#43)
Choix de mise en œuvre validés ; tous DÉCIDÉ.

1. Les intermédiaires sont renouvelés au dernier tiers de leur vie **avec la même clé** : les certificats émis et la liste de révocation restent valables. Rotation de clé des intermédiaires : lot ultérieur.
2. L'intermédiaire « services » porte aussi l'usage `clientAuth`, pour le certificat du nœud présenté à son pair (ADR-0015, A3.6).
3. Un changement des noms de l'appliance **remplace** les contraintes de noms de « services » et de « déverrouillage » (recertification des intermédiaires) ; il ne les additionne pas.
4. Certificat du point de déverrouillage : 30 jours ; le mode dégradé n'est pas encore câblé.
5. CSR acceptées en ECDSA-SHA384 seulement, sujet et noms demandés toujours ignorés ; assouplissement seulement si un client nomade l'exige.
6. Une feuille qui dépasserait la validité de son intermédiaire est tronquée à celle-ci.
7. Liste de révocation valable 7 jours ; sujets `O=CloisonOS`, `OU=<identifiant aléatoire de l'autorité>` ; identifiants de clé en SHA-256 tronqué (RFC 7093).
8. Sans nom fourni, le certificat de l'API est émis pour `api.cloison.internal`.
9. La racine est aussi écrite dans le répertoire de données de l'API (`root.crt`), pour sa distribution.
10. L'API sert la chaîne complète, racine comprise, pour que la CLI puisse obtenir la racine à partir de son empreinte (ADR-0018, révision du 2026-12-26).

## Révision du 2026-12-27 : autorité émettrice, connecteurs externes modulaires (porteur)
DÉCIDÉ (2026-12-27, porteur) ; remplace le point 8 de la révision du 2026-12-25 (trois modes de PKI externe).

1. **L'appliance reste toujours l'autorité émettrice** (Tier 3, *issuing CA*) : c'est elle qui signe les certificats de l'appliance, des automates et des clients nomades, quelle que soit la PKI de rattachement. *Exception depuis le 2026-12-31, pour les seuls clients nomades : révision de ce jour.*
2. **Rattachement** : par défaut à son intermédiaire **interne** (mini-PKI) ; en option, à une **autorité externe** qui signe alors l'autorité émettrice de l'appliance et fournit la chaîne jusqu'à sa racine.
3. Le mode « émission entièrement déléguée au moteur PKI externe » (ancien mode 3) est **abandonné** : l'émission ne quitte jamais l'appliance.
4. **Clients nomades : émission sur CSR uniquement** ; l'appliance ne génère pas de clé pour un client (ADR-0039, A34.9).
5. **Connecteurs externes modulaires** : le support des PKI et des coffres externes passe par des connecteurs derrière une interface stable de `cloison-secretd`. Ajouter une solution externe, c'est ajouter un connecteur, sans modifier le socle (scellement, autorité émettrice, API). Même règle pour les secrets (ADR-0015, révision du 2026-12-27).
6. **Seule cible externe officiellement supportée pour l'instant : OpenBao.** Les autres (HashiCorp Vault, AD CS, etc.) restent possibles par connecteur, sans support officiel.
7. **Structure de la chaîne interne** : tranchée le jour même, voir la révision suivante (A36).

## Révision du 2026-12-27 : chaîne à trois niveaux, autorités émettrices (A36)
Principe **DÉCIDÉ** (2026-12-27, porteur) ; répartition des autorités émettrices **PROPOSÉ** (arbitrage délégué par le porteur, à confirmer).

1. **Trois niveaux** (DÉCIDÉ) : racine (Tier 1), intermédiaires (Tier 2), autorités émettrices (Tier 3). L'intermédiaire porte la politique (contraintes de noms, usages) ; l'autorité émettrice est **l'interface joignable par l'API**, qui signe sur CSR.
2. **Pas de Tier 3 systématique** (DÉCIDÉ) : un intermédiaire dont les certificats ne sont jamais demandés par CSR à travers l'API émet lui-même ; seuls ceux qui signent sur CSR reçoivent une ou plusieurs autorités émettrices.
3. **Répartition** (PROPOSÉ) :

   | Intermédiaire (Tier 2) | Autorité émettrice (Tier 3) | Émet | Raison |
   |---|---|---|---|
   | **services** | aucune | lui-même : certificats serveurs de l'appliance (API, IKEv2, portail), certificat du nœud pour son pair | demandes internes seulement, jamais sur CSR externe ; les certificats publics passent par ACME |
   | **déverrouillage** | aucune | lui-même : certificat du point de déverrouillage (30 jours) | interne, aucun CSR externe |
   | **identités** | **nomades** | certificats des clients nomades, 1 an, sur CSR ; liste de révocation obligatoire | CSR par l'API (interface web, CLI) |
   | **identités** | **automates** | certificats mTLS des comptes de service, 24 h au plus, sur CSR ; pas de liste de révocation (durée courte) | CSR par l'API (Terraform, Ansible) |

   Deux autorités émettrices sous « identités » plutôt qu'une : `cloison-ikev2d` ne fait confiance qu'à « nomades » et l'API (mTLS) qu'à « automates ». Un certificat d'automate ne peut donc pas ouvrir de tunnel, ni un certificat nomade appeler l'API. La liste de révocation ne couvre que les nomades, et la compromission d'une autorité émettrice ne touche que sa population. *Depuis le 2026-12-31, « nomades » devient une autorité par population : révision de ce jour.*
4. **Contraintes de chemin** (PROPOSÉ) : racine sans limite de longueur de chemin ou `pathLenConstraint` 2 ; « identités » `pathLenConstraint` 1 ; « services », « déverrouillage » et autorités émettrices `pathLenConstraint` 0. Les contraintes de noms de l'intermédiaire valent pour ses autorités émettrices.
5. **Durées** (PROPOSÉ) : racine 10 ans (inchangé) ; intermédiaires 5 ans ; autorités émettrices 2 ans, renouvelées au dernier tiers avec la même clé (révision du 2026-12-26, point 1). Un certificat nomade d'un an reste ainsi toujours dans la validité de son autorité émettrice (révision du 2026-12-26, point 6).
6. **Autorité externe** : elle signe l'intermédiaire ; l'appliance garde ses autorités émettrices (révision précédente, points 1 et 2). La chaîne a la même forme avec ou sans autorité externe.
7. **Mise en œuvre** : reprise de `internal/pki` (cloisonos) et de la confiance de `cloison-ikev2d` et de l'API ; ticket à ouvrir après confirmation.

## Révision du 2026-12-28 : obtention et renouvellement des certificats des comptes de service (porteur)
DÉCIDÉ (2026-12-28, porteur) ; vaut pour tous les comptes de service : collecteurs de métriques (ADR-0040), Terraform/OpenTofu, Ansible.

1. **Par l'API de l'appliance**, qui s'appuie sur la mini-PKI (autorité émettrice « automates », A36) : `POST /api/v0/service-accounts/{account}/certificates`, sur CSR, certificat de 24 h au plus. Une autorité externe (OpenBao) peut signer l'intermédiaire, jamais émettre ces certificats (révision du 2026-12-27).
2. **Première obtention** : un administrateur crée le compte et soumet la première CSR. La clé privée ne quitte jamais le client.
3. **Renouvellement** : le client rappelle la même route, authentifié par son certificat **encore valable**, avec une **nouvelle clé**. Il ne renouvelle que son propre compte, sans élargir ses droits.
4. **Révocation** : l'API vérifie à chaque requête que le compte est actif ; un compte désactivé perd l'accès aussitôt, renouvellement compris, sans attendre l'échéance.
5. **Aucun délai de grâce** : un certificat expiré ne renouvelle rien ; un client arrêté plus de 24 h est réinscrit par un administrateur.
6. **Outil** : une commande de la CLI (nom PROPOSÉ : `cloison cert renew`), lancée par une tâche planifiée aux deux tiers de la vie du certificat, soit vers 16 h. Clé et certificat remplacés ensemble, de façon atomique ; clé en `0600`.
7. **Protocoles écartés** : ACME (RFC 8555) prouve le contrôle d'un nom de domaine, pas l'identité d'un compte ; EST (RFC 7030) a le bon principe, le renouvellement par le certificat en cours, mais impose des formats hors du JSON strict (ADR-0041) et peu d'outils le parlent. L'appliance reste **cliente** ACME pour ses propres certificats publics.

## Révision du 2026-12-28 : mini-PKI dans `cloison-secretd`, clé TLS de l'API (cloisonos#9)
DÉCIDÉ (A45, 2026-12-28, porteur). Met en œuvre A23 § 10 ; le détail du démon est dans l'[ADR-0015](ADR-0015-secrets-management.md), révision du même jour.

1. **Clé TLS de l'API** : tirée en mémoire par `cloison-apid`, à chaque démarrage et à chaque renouvellement, jamais écrite ni connue de `cloison-secretd`, qui n'en reçoit qu'une demande PKCS #10 et rend la chaîne.
2. **Écarté : la signature déléguée** (clé gardée par `cloison-secretd`, une signature par poignée de main, par le socket). La clé ne serait plus dans l'API, mais l'arrêt de `cloison-secretd` couperait aussitôt l'API, chaque connexion venue du réseau l'atteindrait, et une API compromise s'en servirait comme d'un oracle de signature.
3. **Contrepartie** : une clé volée dans la mémoire de l'API sert jusqu'à l'échéance du certificat, et aucune révocation n'est contrôlée par la CLI pour ce certificat. Il vaut donc **7 jours** au lieu de 90, son renouvellement étant automatique et sans coupure. Cela ne vaut que pour l'API : les autres certificats serveurs (IKEv2, portail) restent à **90 jours**.
4. **Noms** : donnés à `cloison-secretd`, non à l'API. Une API compromise ne peut ni se faire certifier sous un autre nom, ni élargir les contraintes de noms.
5. **Renouvellement** : au dernier tiers de la vie du certificat, ou quand la chaîne change (contrôle chaque heure). Un changement de noms de l'appliance est donc pris en compte dans l'heure, ou aussitôt si l'API est relancée. `cloison-secretd` absent : le certificat courant sert toujours, nouvel essai avec recul (30 s au plus).
   - **Limite** : une panne de `cloison-secretd` plus longue que la vie restante du certificat, soit de 2,3 à 7 jours selon son âge, le laisse expirer. Les clients refusent alors l'API ; il n'y a pas de repli, la console reste accessible.
   - **Alerte** à l'audit (`tls.certificate.unavailable`, avec l'échéance) dès le premier échec, puis chaque heure et à l'expiration : une cinquantaine de rappels au moins avant l'échéance. Hors renouvellement, l'API n'interroge `cloison-secretd` que chaque heure : la panne peut n'être vue qu'après ce délai.
   - **Reprise** : au retour du démon, l'API obtient seule un nouveau certificat, en 30 s environ, sans relance et sous la même racine (`tls.certificate.recovered`).
6. **Racine** : stable ; elle ne change que si le cache scellé est perdu. La console lit son empreinte dans le répertoire de `cloison-secretd`, que l'API ne peut pas modifier. L'API en garde une copie pour sa distribution (point 9 de la révision du 2026-12-26).

## Révision du 2026-12-30 : clé partagée IPsec et autorités émettrices (porteur, A50)
Elle prime sur le § 3 là où il diffère.

1. **Clé générée** (DÉCIDÉ) : **48 caractères** `[A-Za-z0-9]`, le premier différent de `0`, soit environ 285 bits. Elle remplace les 64 caractères proposés : même sécurité utile, avec une marge sous les plafonds de 64 caractères (AWS). Elle respecte toutes les limites trouvées dans les documentations des équipements courants et des VPN d'AWS, Azure, Google Cloud, Scaleway et OVHcloud ; plusieurs éditeurs ne publient pas la leur.
2. **Clé saisie** (DÉCIDÉ) : admise quand le pair l'impose, avec contrôle de robustesse.
3. **Autorités émettrices « nomades » et « automates » séparées** : la répartition de la révision du 2026-12-27 (A36, point 3) est **DÉCIDÉ**.
4. **Scaleway** accepte désormais une clé fournie par le client ; le constat contraire du § 2 est périmé.

**Sources** (consultées le 2026-12-30) : [AWS, options de tunnel](https://docs.aws.amazon.com/vpn/latest/s2svpn/VPNTunnels.html) ; [Scaleway Site-to-Site VPN](https://www.scaleway.com/en/docs/site-to-site-vpn/).

## Révision du 2026-12-31 : autorités des nomades et des pairs (A52, A54, A55)
**Vocabulaire** : une *autorité émettrice* (Tier 3) est l'intermédiaire de la mini-PKI, placé sous l'intermédiaire « identités » (Tier 2), qui signe les certificats des postes d'une population.

**Autorité externe** : le cas visé est la PKI interne d'une entreprise (AD CS, par exemple), pleinement admise. L'administrateur charge les certificats de sa racine et de ses intermédiaires ; ces autorités n'ont pas à être reconnues par les navigateurs. Les postes gardent les certificats que leur DSI leur fournit. Seule la **clé privée** d'une autorité est refusée : l'appliance vérifie des certificats, elle n'en signe pas au nom du client, et n'en a donc pas besoin.

DÉCIDÉ (porteur) :
1. **L'autorité décide de la population d'un poste** ([ADR-0019](ADR-0019-remote-access-vpn.md), révision du même jour). Un certificat se désigne par son émetteur et son numéro de série.
2. **Une autorité par population de nomades**, au lieu d'une seule « nomades » pour toutes. Par défaut, c'est une autorité émettrice de la mini-PKI, sous « identités », avec sa liste de révocation. « Automates » ne change pas.
3. **Au choix du client, une autorité externe**, quand CloisonOS ne fournit pas les certificats des postes : le certificat de la racine, obligatoire, et ceux de zéro à trois intermédiaires. Une clé privée jointe fait refuser la demande, sans être journalisée.
4. **Exception au point 1 de la révision du 2026-12-27** (« l'appliance reste toujours l'autorité émettrice »), qu'elle renverse en partie : pour les clients nomades d'une population à autorité externe, l'appliance n'émet pas, elle vérifie. La règle reste entière pour les certificats de l'appliance et des automates, et pour les populations à autorité interne. L'appliance ne demande jamais d'émission à la PKI externe : le point 3 de la même révision ne change pas.
5. **Tunnel de sites par certificat** (A54) : l'administrateur charge les certificats de l'autorité du pair et déclare l'identité attendue ; les deux sont obligatoires.

DÉCIDÉ (porteur, A56 ; champs, routes et contrôles : [référentiel, § 8 ter.4](../architecture/api-routes.md#8-ter4-tunnels-nomades-et-leurs-clients)) :
6. **Qui signe les postes** : la racine est unique. Sans intermédiaire, elle signe les postes ; avec un seul, c'est lui ; avec deux ou trois, l'administrateur désigne explicitement ceux qui signent (`signs_clients`), les autres ne servant que de liaison. Plusieurs peuvent signer, par exemple pendant une migration de PKI. Un poste n'est admis que si l'une de ces autorités a signé **directement** son certificat. strongSwan ne contrôle que la présence d'une autorité dans la chaîne : un contrôle de l'émetteur direct est à ajouter, par un mécanisme à choisir et à essayer. La racine n'est jamais celle d'une autorité reconnue par les navigateurs.
7. **Autorités qui se recouvrent** : refusées pour deux tunnels nomades de même adresse et de même port, sauf critère qui les départage.
8. **Révocation** : l'appliance ne peut pas signer la liste d'une autorité externe. Elle bloque localement un certificat, par émetteur et numéro de série, et applique la liste du client, une par autorité, chargée par l'API, sans téléchargement automatique dans le MVP. Une liste périmée est gardée avec une alerte ; refus strict en option.
9. **Certificat de la passerelle** : toujours émis par la mini-PKI ; les postes du client doivent faire confiance à sa racine. Un certificat de passerelle signé par une PKI externe est hors MVP.
10. **Création** : l'autorité interne est créée avec le tunnel si aucune n'est citée. Elle survit au tunnel, et ne se supprime que si aucun tunnel ne l'emploie.

11. **Algorithmes d'une chaîne externe** : ECDSA P-256 ou P-384, ou RSA de 3072 bits au moins, signatures SHA-256 au moins ([ADR-0009](ADR-0009-crypto-policy.md)).
12. **Remplacement d'une autorité externe** : les sessions qui ne sont plus admises sont coupées.

OUVERT : taille admise pour une liste de révocation (B35).
