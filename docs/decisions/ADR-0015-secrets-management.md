# ADR-0015 — Gestion des secrets : cloison-secretd, cache scellé, KEK

- **Statut** : cible `cloison-secretd` + cache local scellé obligatoire **DÉCIDÉ** ; schéma de clés et appliance autonome **DÉCIDÉ** le 2026-12-26 (A3, A4, voir la révision) ; mise en œuvre de `cloison-secretd` minimal **DÉCIDÉ** le 2026-12-28 (A44)
- **Liens** : [security-model.md §1](../architecture/security-model.md)

## Décidé
- Pas de secret en clair au repos ; injection en mémoire (VICI, HAProxy runtime API, include BIRD sur tmpfs).
- `cloison-secretd` (Go, mlock, socket Unix, politique par Enclave, Capsicum) ; OpenBAO source de vérité ; cache avec leases.
- **Cache local scellé toujours requis** (OpenBAO potentiellement injoignable au boot).

## Proposition du porteur
Clé symétrique CBC compilée dans `cloison-secretd` ; 2 slots numérotés ; rotation à chaque release ; rechiffrement à la montée de version ; source externe OpenBAO/Vault optionnelle.

## Contre-proposition [PROPOSÉ]
- Garder la rotation 2 slots + rechiffrement.
- Pas de clé compilée commune (seulement pepper HKDF) ; AEAD AES-256-GCM / ChaCha20-Poly1305 au lieu de CBC.
- DEK → KEK par appliance → facteur de scellement : vTPM / **unseal par le pair du cluster (Shamir, défaut recommandé)** / OpenBAO Transit / mode dégradé (socle seul).
- Standalone : vTPM > KEK lisible seulement par l'uid de `secretd` (ugidfw, securelevel ≥ 2, `schg`, dataset dédié) > unseal opérateur optionnel. Limite : pas de protection contre un snapshot disque sans facteur matériel/externe.
- Locked : aucun secret sur disque ; Flex : fallback fichier chiffré toléré.

## Révision du 2026-12-26 : arbitrages A3 et A4 (porteur)
Elle prime sur les sections précédentes là où elles diffèrent. Tous les points sont DÉCIDÉ.

### Schéma de clés (A3)
1. **Pas de clé compilée commune** dans le binaire (CVE-2019-6693) : la proposition d'une clé CBC compilée est remplacée.
2. **Hiérarchie DEK → KEK → facteur de scellement** : la DEK chiffre les données, la KEK chiffre la DEK ; la KEK est tirée au hasard à l'installation, propre à chaque appliance.
3. **Algorithmes** : AES-256-GCM (AEAD), dérivation HKDF-SHA-384, bibliothèque standard de Go.
4. **Rotation par deux emplacements numérotés**, appliquée à la KEK : à chaque version de l'OS, après une restauration, ou à la demande d'un Keys Administrator. Seule la DEK est rechiffrée.
5. **Pepper** compilé, entrée de HKDF pour la séparation des usages, jamais une clé à lui seul ; **fixe**, sans rotation par version.
6. **Facteurs de scellement**, par ordre de préférence :
   1. TPM physique ou vTPM, détecté automatiquement ;
   2. pair du cluster : la KEK est partagée en deux parts, une par nœud ; le pair rend sa part par mTLS après vérification du certificat du nœud, émis par l'intermédiaire « services » (ADR-0026, révision du 2026-12-25) ;
   3. OpenBao ou Vault Transit ;
   4. mode dégradé explicite : socle seul (`default`, sonde, management), en attente du déverrouillage.
7. **Cluster** : le pair ne suffit pas, car un redémarrage simultané des deux nœuds (coupure de courant) le rendrait indisponible. Un **second facteur est obligatoire** (TPM, Transit ou opérateur), choisi à l'installation.
8. **Locked** : aucun secret en clair sur disque, seul le cache scellé y est écrit. **Flex** : fichier chiffré toléré en repli.

### Chiffrement des données et appliance autonome (A4)
1. **Données chiffrées, système en clair** : l'image système, publique, en lecture seule et vérifiée par sa signature, n'est pas chiffrée. Un dataset de données (par exemple `cloison/data` : configuration, cache scellé, journaux, état) utilise le chiffrement natif de ZFS (AES-256-GCM). La configuration (topologie, règles, comptes) est ainsi protégée d'une copie du disque. Le chiffrement natif d'OpenZFS est à éprouver sur le banc avant la mise en œuvre, notamment l'envoi chiffré.
2. **Une seule clé** : la clé du dataset est la KEK, protégée par le facteur de scellement. Un déverrouillage ouvre les données et le cache. Le déverrouillage par l'opérateur devient le facteur « opérateur ».
3. **Jamais dans le chargeur de démarrage** : le socle démarre en mode dégradé, puis le déverrouillage vient automatiquement (pair, Transit, TPM) ou de l'opérateur. Le chargeur n'a pas de réseau, et en cloud la saisie passerait par la console web de l'hébergeur.
4. **Déverrouillage par l'opérateur** : par l'API, la CLI ou le web, avec authentification et TOTP ; par la console en secours. Phrase de passe dérivée par Argon2id, ou clé matérielle FIDO2 (`hmac-secret`) ou PIV. Le certificat de l'API en mode dégradé, hors du dataset chiffré, est émis par un **intermédiaire dédié au déverrouillage**, à clé propre et certificat court : une copie du disque permettrait au plus d'usurper ce point de déverrouillage, sans accès aux données.
5. **TPM** : vTPM ou TPM détecté et utilisé d'abord. Le pilote `tpm(4)` et la chaîne de mesure du démarrage de FreeBSD sont à vérifier sur le banc (Hyper-V, VM de génération 2) avant de choisir les mesures auxquelles lier la KEK.
6. **KEK locale seule** (lisible par le seul uid de `cloison-secretd` via `mac_bsdextended`, `securelevel` 2, fichiers `schg`, dataset dédié ; KEK gardée en mémoire verrouillée) : **refusée en Locked**, qui impose au moins un facteur parmi le pair, Transit, le TPM et l'opérateur ; **permise en Flex**. Une appliance cloud autonome en Locked demande donc l'opérateur à chaque redémarrage, sauf OpenBao disponible. Passer à `securelevel` 2 (le rôle `hardening` pose 1) suppose pf et les modules chargés avant, et le NTP authentifié (ADR-0028).
7. **Limites à dire au client** : sans TPM ni facteur externe ou opérateur, rien ne résiste à une copie complète du disque (affiché et journalisé à l'installation en Locked, affiché en Flex). Aucun schéma logiciel ne protège d'un hébergeur lisant la mémoire de la VM en cours d'exécution ; les VM confidentielles (AMD SEV-SNP) sont à étudier plus tard.
8. **Hébergeurs** (porteur, 2026-12-26) : pas de vTPM sur les instances cloud Scaleway et OVHcloud ; TPM physique sur les offres Elastic Metal et Bare Metal ; vTPM sur Hyper-V en local.

### Mise en œuvre du premier lot (2026-12-26, cloisonos#43)
Validée par le porteur ; DÉCIDÉ.
1. Le facteur KEK locale scelle la KEK par une clé locale, plutôt que d'écrire la KEK elle-même ; une rotation de la KEK ne change pas cette clé.
2. Si le cache ne s'ouvre que par la KEK précédente, une rotation est refaite aussitôt, avec une alerte d'audit.
3. Argon2id du facteur opérateur : 3 passes, 64 Mio, 4 voies (RFC 9106), bornes de 2 passes et 19 Mio à 16 passes et 1 Gio. Argon2id n'est pas approuvé FIPS : il ne sert qu'à dériver la clé de déverrouillage.
4. En Locked, l'API refuse de démarrer tant qu'aucun facteur autre que la KEK locale n'est disponible.
5. **Reportés à `cloison-secretd`** (cloisonos#9) : KEK gardée en mémoire verrouillée (`mlock`, A4.6), dataset dédié à la clé locale, rotation automatique de la KEK à chaque version de l'OS (A3.4).


## Révision du 2026-12-27 : coffres externes par connecteurs modulaires (porteur)
DÉCIDÉ (2026-12-27, porteur).

1. Le support des coffres externes (source de secrets, Transit pour le scellement) passe par des **connecteurs modulaires** derrière une interface stable de `cloison-secretd`. Une nouvelle solution externe s'ajoute par un connecteur, sans modifier le socle (cache scellé, KEK, facteurs de scellement, API).
2. **Seule cible externe officiellement supportée pour l'instant : OpenBao** (secrets et Transit). HashiCorp Vault et les autres restent possibles par connecteur, sans support officiel.
3. Même règle pour la PKI externe (ADR-0026, révision du 2026-12-27).

## Révision du 2026-12-28 : mise en œuvre de `cloison-secretd` minimal (cloisonos#9)
DÉCIDÉ (A44, 2026-12-28, porteur). Reprend les points reportés le 2026-12-26 (mise en œuvre du premier lot, point 5).

1. **Séparation** : le cache scellé, la clé locale, la KEK, la DEK et les clés de la mini-PKI quittent `cloison-apid`, exposée au réseau, pour `cloison-secretd`. L'API n'a plus qu'une clé TLS, en mémoire (ADR-0026, révision du 2026-12-28 sur `cloison-secretd`).
2. **Privilèges** : utilisateur `cloisonsecret` (uid 603). Le démon démarre en root, seulement pour verrouiller la mémoire des clés (`mlock`, réservé à root par le durcissement) et poser son socket ; il passe ensuite sans retour sous son utilisateur, puis en mode capacité (Capsicum), **avant de lire le premier secret** : ni réseau, ni fichier hors de ses deux répertoires. Ni traçage ni vidage mémoire.
3. **Socket** `/var/run/cloison/secretd.sock`, `root:cloisonapi`, `0660`. Identité de l'appelant établie par le noyau (`LOCAL_PEERCRED`). Protocole `CLOISON-SECRETD/1` : une requête par connexion, une seule écriture admise, tailles, délais, connexions et débit bornés, opérations et motifs en listes fermées.
4. **Politique** : tout refusé par défaut, root compris. Seul l'uid de l'API a droit à deux opérations, toutes deux publiques dans leur résultat : lire la chaîne, faire émettre son certificat sur une demande PKCS #10. **Aucune opération ne rend une KEK, une DEK ni une clé privée.**
5. **Politique par Enclave** (jalon J2) : l'Enclave fait déjà partie de l'identité. `LOCAL_PEERCRED` ne dit pas de quelle jail vient l'appelant : chaque Enclave aura **son propre socket**, seul monté chez elle.
6. **Mémoire verrouillée** (A4.6) : KEK, DEK et clé locale hors du tas de Go, dans des pages verrouillées, exclues des vidages, effacées dès qu'elles ne servent plus. **Limite** : les clés dérivées, l'état d'AES et les clés privées de la PKI passent par le tas, que la bibliothèque standard impose. La swap chiffrée à clé éphémère et l'absence de vidage en réduisent la portée.
7. **Dataset de la clé locale** : `<pool>/cloison-secretd-key`, hors de l'environnement de démarrage ; le démon refuse de démarrer s'il n'est pas monté. Il reste monté : le démonter après lecture n'apporte rien contre root, qui le remonte, et empêcherait la rotation.
8. **Rotation de la KEK** (A3.4) : au premier démarrage sous une autre version de l'OS (`VERSION_ID`), sur les deux emplacements. La version est notée dans chaque emplacement, sans être authentifiée : la modifier ne fait qu'avancer ou retarder une rotation. Un échec n'arrête pas le service : alerte, puis nouvel essai chaque heure. La clé locale, elle, ne change pas.
9. **Jamais recréé** : si aucun facteur n'ouvre un cache existant, le démon s'arrête sans y toucher.
10. **Locked** : `cloison-secretd` refuse la KEK locale seule et ne démarre pas ; l'API, sans certificat, n'ouvre pas son socket (remplace, à l'identique dans ses effets, le point 4 de la mise en œuvre du premier lot).
11. **Couches d'A4.6 reportées**, évaluées et non activées dans le MVP :
    - **`mac_bsdextended`** : utile contre un autre démon compromis tournant en root sous Capsicum ou en jail, pas contre root lui-même, qui peut changer les règles ou prendre l'uid. Activé avec les jails de J2, après essai sur le banc avec sauvegarde, `zfs send` et généralisation.
    - **`securelevel` 2** : d'après security(7), interdit l'écriture directe sur les disques et les changements d'heure de plus d'une seconde. Il ne fige pas les règles de pf : c'est le niveau 3. Activé après essai sur le banc de ntpd-rs (premier calage de l'heure) et des opérations sur le pool (mise à jour, `growfs`).
    - **`schg`** : réservé aux binaires et aux scripts rc ; écarté pour le cache scellé et la clé locale, que la rotation réécrit.
12. **Reste à faire** : graines TOTP, clé du dataset de données (A4), facteurs TPM, pair, Transit et opérateur, connecteurs externes (l'interface des facteurs est en place). Le cache scellé est encore dans l'environnement de démarrage : un retour à une version précédente de l'OS ramène un ancien état de la PKI, toujours lisible par la clé locale ; il passera dans `cloison/data` avec A4, après le MVP. État de `cloison-secretd` dans la route d'état : cloisonos#81.

## Références
FortiGate CVE-2019-6693, `private-data-encryption` (FortiOS 6.4+), TPM physique uniquement, fuite ~15k configs (janv. 2025).
