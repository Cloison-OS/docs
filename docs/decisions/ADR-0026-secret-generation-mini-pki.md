# ADR-0026 — Génération des secrets, contrôle de robustesse, mini-PKI et rôles d'administration des secrets

- **Statut** : principes, contournement par case à cocher, mini-PKI et rôles **DÉCIDÉ** (2026-12-12, porteur) ; paramètres et mise en œuvre **PROPOSÉ** ; limites des fournisseurs **à valider**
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
