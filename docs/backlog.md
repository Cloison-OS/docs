# Backlog

Priorités indicatives (P1 = prochain).

**Jalon en cours : [MVP Flex](mvp-flex.md)** (2026-12-26), premier qcow2 testable de bout en bout ; il prime sur l'ordre des priorités ci-dessous.

## P1 — Cadrage
- [ ] Faire arbitrer les propositions en attente ([open-questions.md](open-questions.md) §A).
- [ ] **ADR d'architecture consolidé** (Scaleway multi-AZ, ZFS, stack, Enclaves/Perimeters/binding, chaîne d'authentification VPN).
- [ ] **Matrice BP-028 → FreeBSD** : règles applicables, adaptations, niveau E, par flavor. Première version Flex (R1–R80, BP-028 v2.0) : `build/ansible/roles/hardening/README.md` (2026-12-13) ; reste la colonne Locked et le niveau E.
- [x] Recherche d'un nouveau nom : **CloisonOS** (ADR-0023, 2026-12-12).
- [ ] Recherche d'antériorité CloisonOS par un CPI (INPI/EUIPO/OMPI 9/42).
- [x] Organisation GitHub `Cloison-OS` (plan Free) : dépôts publics `.github`, `cloisonos`, `build`, `compliance` ; licence BSD-2-Clause (ADR-0024).
- [x] Domaine `cloison-os.fr` (OVHcloud, 10 ans, avec messagerie).
- [x] Délégation DNS de `cloison-os.fr` vers Scaleway, DNSSEC actif (enregistrement DS publié, réponses validées).
- [ ] Achat des domaines `cloisonos.fr`, `cloisonos.com`, `cloison-os.com` (DÉCIDÉ, 2026-12-12) : ne laisser aucune variante disponible au détournement de référencement.
- [ ] Remplacer les clés API historiques (GitHub PAT, clés Scaleway, clés OVH) par des **comptes de service OAuth** aux droits très fins (DÉCIDÉ comme cible, 2026-12-12), une fois les actions récurrentes maîtrisées. D'ici là, les clés actuelles sont temporaires et à révoquer après l'initialisation.

## P2 — Socle OS
- [ ] Inventaire de la base minimale : `src.conf` `WITHOUT_*`, justification binaire par binaire.
- [ ] Contrôle CI « aucun interpréteur dans l'image ».
- [ ] Liste des protocoles/algorithmes « jamais compilés » (livrable de conformité) ; options de build strongSwan, OpenSSL ; OpenSSH absent de l'image, serveur comme client (paquet `FreeBSD-ssh` supprimé et contrôlé à la finalisation, ADR-0029).
- [ ] Pipeline poudriere + deux flavors (Flex/Locked) ; image immuable ; BEs ZFS.
- [ ] Noyau de test du banc : `INVARIANTS`, `WITNESS`, `KASAN` (J3, ADR-0011).
- [ ] Noyau allégé de la première version Locked : configuration justifiée, mise à zéro mesurée, reconstruction automatisée à chaque avis de sécurité (ADR-0011).
- [ ] Étude du patchset CloisonOS Locked, après sa première version (sélection des durcissements HardenedBSD).
- [ ] Schéma des datasets ZFS et propriétés.

## P3 — Réseau
- [ ] Spécification du schéma déclaratif (Enclave, Perimeter, binding, tunnel, peer profile) et des validations API.
- [ ] Algorithme de dérivation TS/CHILD_SA/pf/BIRD depuis l'intention ; règles de priorité et détection de recouvrement.
- [ ] Gestion du pool FIB.
- [ ] (Après le MVP) Redondance déclarée entre deux tunnels d'un même site ; traduction de la source ; VLAN et LAGG ; sortie Internet d'un Perimeter (ADR-0005, ADR-0025).
- [ ] Profils de pairs v1 + banc d'interop CI (FortiGate, Stormshield, Azure, AWS, Scaleway).
- [ ] Bascule multi-AZ Scaleway.

## P4 — Plateforme
- [ ] API Go (si validé) : RBAC par Enclave, audit, versions de config, export Git signé.
- [ ] Jeu d'attaques de l'API à chaque livraison (`bin/attaque-api`, lab#19 ; ADR-0038).
- [ ] (Après le MVP) Bannissements croissants des tentatives frauduleuses sur le service web, par table pf (cloisonos#67 ; ADR-0038).
- [ ] Validation stricte du JSON reçu par l'API (ADR-0041) : point d'entrée unique, I-JSON, schémas par route, re-sérialisation, corpus d'attaques et fuzzing.
- [x] Spécification OpenAPI 3.1 de l'API dans `cloisonos`, produite depuis le code Go, et test de conformité en CI des routes enregistrées (ADR-0038, cloisonos#45).
- [ ] Interface de documentation de l'API, Flex seulement (outil et chemin à arbitrer : A41).
- [ ] Mise en conformité de l'API existante avec la révision A32 : préfixe `/api/v0/`, erreurs RFC 9457, `/api/v0/enclaves/automatic`, désignation par nom et UUID court, tailles des corps (ADR-0038).
- [ ] CLI `cloison`.
- [ ] `cloison-init` : datasources, sous-ensemble cloud-config, namespace `cloison:`.
- [ ] **Prioritaire (2026-12-24)** : mini-PKI de l'appliance (premier lot fusionné le 2026-12-26, cloisonos#43) dans `cloison-secretd` (A23 validé le 2026-12-25 ; A3 et A4 validés le 2026-12-26), puis Vault/OpenBao en cible ; préalable à la vérification du certificat de l'API par la CLI (ADR-0018, révision du 2026-12-24).
- [ ] Banc : chiffrement natif d'OpenZFS sur le dataset de données (déverrouillage après le démarrage, envoi chiffré, montée de version), avant la mise en œuvre d'A4 (ADR-0015, révision du 2026-12-26).
- [ ] Banc : `tpm(4)` et chaîne de mesure du démarrage FreeBSD sur Hyper-V (VM de génération 2), pour choisir les mesures liant la KEK (ADR-0015).
- [ ] `cloison-secretd`, suite de la version minimale (cloisonos#9 : socket, cache scellé, `mlock`, dataset dédié, rotation à chaque version de l'OS ; ADR-0015, révision du 2026-12-28) : politique par Enclave avec un socket par Enclave (J2), graines TOTP, facteurs TPM, pair, Transit et opérateur, essais de `mac_bsdextended` et de `securelevel` 2 sur le banc, composant `secretd` de la route d'état (cloisonos#81).
- [ ] Console fermée TUI.
- [ ] Console : entrée « revenir à l'adressage d'initialisation » (ADR-0025, A53).
- [ ] (Après le MVP) Création libre d'Enclaves (ADR-0025).
- [ ] Authentification web (SSO, passkeys, local + TOTP), console, API.
- [ ] Interface web minimale du MVP (jalon J4c, 2026-12-27), puis interface complète selon ADR-0039 : mise en page hybride, mobile, densité réglable, vues Enclaves, interfaces, tunnels, nomades, journaux (cloisonos#48, cloisonos#22).
- [ ] Route d'audit `GET /api/v0/audit` dans le référentiel puis l'API (ADR-0039, A34.11).
- [ ] Métriques (ADR-0040) : collecteur du socle et route de collecte (cloisonos#76) ; module optionnel Alloy réduit, envoi des métriques, journaux et traces, archivage S3 (build#41).
- [ ] Connecteurs modulaires des PKI et coffres externes dans `cloison-secretd`, OpenBao seule cible officielle (ADR-0015, ADR-0026, révisions du 2026-12-27).
- [ ] Provider OpenTofu ; intégration AWX/Squest.
- [ ] Référentiel d'audit BP-028 + Lynis, rapports.
- [ ] Base de connaissances : applications TOTP compatibles SHA-256 (Aegis, Stratum, Bitwarden, Proton, Yubico Authenticator avec une clé OATH, pas une clé FIDO2 seule comme la YubiKey Bio, FreeOTP ; état 01/2027) et incompatibles (Microsoft Authenticator, Google Authenticator) ; identifiants communs aux instances d'une même image (README Ansible, « Limites connues »).
- [ ] Site (GitHub Pages, VitePress) : section **« Base de connaissances »**. Elle reprend les limites connues de chaque composant, classées en **voulu** (choix de sécurité : suites ANSSI, RFC 7427, pas d'IKEv1…), **natif** (composant tiers ou protocole : débit borné par charon sous Windows, TCP dans TCP…) ou **défaut connu** (avec son ticket). L'utilisateur final peut ainsi distinguer un vrai défaut de ce qui est voulu ou indépendant de CloisonOS. Source initiale : section « Limites connues » du README de client-windows (client-windows#15).
- [ ] (Faible priorité, P4) Outillage de construction des listes GéoIP et réputation : sources communautaires recompilées, paquets signés et versionnés (ADR-0035).

## P5 — Modules
- [ ] WAF (HAProxy + Coraza + CrowdSec).
- [ ] DNS, DHCP, NTP (choix d'implémentation).
- [ ] VPN d'accès distant IKEv2 : certificat à clé non exportable (TPM, PIV) puis TOTP en EAP-GTC par PAM local (RFC 4739), anti-Evil Twin, connecteurs du second facteur modulaires (ADR-0019, révision du 2026-12-27) ; RADIUS (NPS, FreeRADIUS) : cible future à discuter.
- [ ] (Après le MVP) `cloison-ikev2d` sans root (ADR-0019, 2026-12-31).
- [ ] Clients nomades **Android** et **Linux**, avec IKEv2 sur TCP (RFC 9329) comme le client Windows (ADR-0033, ADR-0039).
- [ ] Plafond de débit paramétrable par tunnel nomade, défaut 20 Mbit/s en réception et 10 Mbit/s en envoi, après stabilisation du VPN (ADR-0034).
- [x] Générateur des règles automatiques par tunnel : ancres pf, alias en lecture seule, mode ANY limité, Port Forward, sonde (ADR-0034 ; cloisonos#32, 2026-12-24). Calcul seul ; limites du mode ANY à mesurer sur le banc.
- [x] Application des règles automatiques : helper privilégié (`pfctl`), résolution DNS des pairs au TTL, exposition dans l'API (ADR-0034 ; helpers#12, cloisonos#36, 2026-12-25). Reste : magasin des déclarations, branchement dans `cloison-apid`.
- [ ] Alias GéoIP et réputation natifs, filtre de source des tunnels en mode ANY (ADR-0035).
- [ ] Dépôts CloisonOS : publication signée, inscription et certificats mTLS, niveaux gratuit et souscrit, exposition par CloisonOS (ADR-0036).
- [ ] Filtrage d'interface par classes d'adresses, premier niveau de filtrage (ADR-0037).
