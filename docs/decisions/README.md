# Index des décisions (ADR)

Conventions de statut : voir [AGENTS.md](../../AGENTS.md#conventions-de-statut). Date des entrées : 2026-12-11, sauf mention contraire.

| ADR | Sujet | Statut |
|---|---|---|
| [0001](ADR-0001-branding.md) | Nom AegiX OS, slogan | **REMPLACÉ** par 0023 (2026-12-12) |
| [0002](ADR-0002-base-os-freebsd.md) | Base FreeBSD, NixOS rejeté | DÉCIDÉ |
| [0003](ADR-0003-filesystem-zfs.md) | ZFS | DÉCIDÉ (2026-12-20) |
| [0004](ADR-0004-isolation-enclaves.md) | Enclaves = VNET jails | DÉCIDÉ ; nommage PROPOSÉ |
| [0005](ADR-0005-perimeter.md) | Perimeter (FIB), `default` | DÉCIDÉ ; pool FIB PROPOSÉ |
| [0006](ADR-0006-ipsec-attachment-model.md) | Binding, `shared`/`dedicated`, sonde | Mixte (voir tableau) |
| [0007](ADR-0007-routing-layering.md) | Étagement BGP/BFD | PROPOSÉ ; parenté DÉCIDÉ |
| [0008](ADR-0008-peer-profiles-cloud-interop.md) | Profils de pairs, interop cloud | PROPOSÉ |
| [0009](ADR-0009-crypto-policy.md) | Crypto ANSSI, pas de dégradation ; profil TLS (TLS 1.3, AES-GCM, X25519MLKEM768/P-384/P-256, FIPS 140-3 compilé) | DÉCIDÉ ; profil TLS et signature IKEv2 (RFC 7427 obligatoire, méthode 1 refusée) 2026-12-21 |
| [0010](ADR-0010-release-flavors.md) | Flex / Locked | DÉCIDÉ ; modalités DÉCIDÉ (2026-12-20) |
| [0011](ADR-0011-hardenedbsd.md) | HardenedBSD inspiration, pas base | PROPOSÉ |
| [0012](ADR-0012-attack-surface-reduction.md) | Réduction de surface, aucun interpréteur | DÉCIDÉ ; méthode PROPOSÉ |
| [0013](ADR-0013-api-language.md) | API en Go, helpers C/Rust sous Capsicum, relais L4 Go (2026-12-21) | DÉCIDÉ ; dépendances Go validées au cas par cas, vendorisées (2026-12-26) |
| [0014](ADR-0014-cloison-init.md) | cloison-init (Go) | DÉCIDÉ ; version minimale du MVP (2026-12-26) : démarrage initial seulement, rejeu par réinitialisation depuis la console ; chaîne secrets PROPOSÉ ; nom d'hôte `cloisonos` par défaut, 31 caractères au plus sans domaine DÉCIDÉ (2026-12-27) |
| [0015](ADR-0015-secrets-management.md) | cloison-secretd, cache scellé, KEK, données chiffrées | DÉCIDÉ (A3, A4, 2026-12-26) ; coffres externes par connecteurs modulaires, OpenBao seule cible officielle (2026-12-27) |
| [0016](ADR-0016-privilege-model.md) | Root, pas de break-glass Locked | DÉCIDÉ (détails 2026-12-20) |
| [0017](ADR-0017-backup-rollback-console.md) | Backup, rollback, console fermée | Exigences, cibles, accès console DÉCIDÉ ; reste PROPOSÉ |
| [0018](ADR-0018-authentication.md) | Authentification | Mixte (voir tableau) ; révision du 2026-12-24 : jeton de la CLI en fichier 0600, saisie hors terminal réservée aux binaires de test, mini-PKI prioritaire DÉCIDÉ ; 2026-12-26 : emplacement du jeton par système, `logout` hors ligne, racine épinglée ; 2026-12-27 : compte initial à la console, mise en œuvre DÉCIDÉ (nom `cloisonos`, marqueur, API en `503 not_initialized`) ; compte d'administration créé à la console (cloisonos#23) DÉCIDÉ, doas limité en Flex, service root dédié en Locked ; phrase de passe acceptée avec ou sans les espaces d'origine (forme exacte, `pam_cloison_passphrase`) DÉCIDÉ ; profils d'appliance de la CLI (cloisonos#64) : terme « profil », création automatique au premier login, compte par défaut et mise en œuvre DÉCIDÉ |
| [0019](ADR-0019-remote-access-vpn.md) | VPN d'accès distant IKEv2 : strongSwan durci (`cloison-ikev2d`), TCP RFC 9329 par `cloison-ikev2-tcpd` (Rust), transport explicite (2026-12-21) | Pas de VPN SSL, implémentation, TCP DÉCIDÉ ; chaîne d'authentification des nomades (certificat puis TOTP en EAP-GTC par PAM, connecteurs modulaires) et anti-Evil Twin DÉCIDÉ (2026-12-27) |
| [0020](ADR-0020-audit-compliance.md) | Audit, BP-028 niveau E | Objectif DÉCIDÉ ; outillage PROPOSÉ |
| [0021](ADR-0021-deployment-target-scaleway.md) | Scaleway 2 AZ, Flexible IP | HYPOTHÈSE |
| [0022](ADR-0022-tooling-names.md) | CLI `cloison`, démons `cloison-*` ; composants recompilés renommés `cloison-*` (ntpd-rs → `cloison-ntpd`) | DÉCIDÉ ; révisé le 2026-12-12 et le 2026-12-21 |
| [0023](ADR-0023-branding-cloisonos.md) | Nom CloisonOS, slogan (2026-12-12) | DÉCIDÉ ; antériorité CPI OUVERT |
| [0024](ADR-0024-licence-bsd-2-clause.md) | Licence BSD-2-Clause (2026-12-12) | DÉCIDÉ ; DCO/CLA OUVERT |
| [0025](ADR-0025-bootstrap-default-enclaves.md) | Image Flex, Enclaves `system`/`mgmt`/`edge`, sélecteurs d'interfaces (2026-12-12) | Enclaves, sélecteurs, chaîne de préparation, placement de l'API (relais L4, TLS dans `system`) DÉCIDÉ |
| [0026](ADR-0026-secret-generation-mini-pki.md) | Secrets générés, contrôle de robustesse, mini-PKI, rôles secrets (2026-12-12) | Principes et mini-PKI DÉCIDÉ (A23, 2026-12-25 ; premier lot 2026-12-26) ; 2026-12-27 : appliance toujours autorité émettrice (Tier 3), émission déléguée abandonnée, connecteurs externes modulaires, OpenBao seule cible officielle DÉCIDÉ ; chaîne à trois niveaux DÉCIDÉ (A36), répartition des autorités émettrices PROPOSÉ ; paramètres PROPOSÉ |
| [0027](ADR-0027-ssh-policy.md) | SSH : clés par population, pas d'Ed25519, sshd non activé par défaut (2026-12-13) | **REMPLACÉ** par 0029 (§ 7, module TOTP, conservé pour la console) |
| [0028](ADR-0028-access-policies.md) | Politiques d'accès par compte/groupe (source, jours, heures), certificats SSH à la demande (2026-12-13) | PROPOSÉ ; § 4 (SSH) caduc |
| [0029](ADR-0029-admin-access-no-ssh.md) | Accès d'administration : API + console, aucun SSH ; TOTP console, codes de secours (2026-12-13) | Pas de SSH, voies, TOTP console, codes de secours DÉCIDÉ ; format, tolérance clavier, recalage PROPOSÉ ; enrôlement TOTP en SHA-256 seul, QR code en couleurs ANSI imposées DÉCIDÉ (2026-12-27), maintenu malgré Microsoft et Google Authenticator, liste d'applications compatibles |
| [0030](ADR-0030-time-sync-ntpd-rs-nts.md) | Heure : ntpd-rs, NTS obligatoire, démon dans `mgmt` avec lien inter-Enclave vers `edge` (2026-12-20) | Implémentation, NTS, placement DÉCIDÉ ; serveurs par défaut (RDEM Systems) et sortie 45.13.156.0/29 et 2a00:6420:ffff:ffff::/125 DÉCIDÉ (2026-12-21) ; reste PROPOSÉ |
| [0031](ADR-0031-dns-upstream-dot-fdn.md) | Résolution DNS de la plateforme : DoT vers FDN (`ns0`, `ns1.fdn.fr`), sortie deux /32 et deux /128 en TCP 853 (2026-12-21) | Résolveurs, DoT, règle et mise en œuvre (DoT strict, DNSSEC local, `local-unbound`, `/etc/hosts`) DÉCIDÉ ; module DNS usagers OUVERT |
| [0032](ADR-0032-admin-interface-services.md) | Interface d'administration : API (TCP 443), écho ICMP, SNMPv3 ; sources limitées aux plages privées, compilées ; OID 68176 (2026-12-21) | Services, sources, SNMPv3, OID DÉCIDÉ ; mise en œuvre PROPOSÉ |
| [0033](ADR-0033-windows-nomad-client.md) | Client nomade Windows : cœur strongSwan, Wintun, interface légère ; certificat pour démarrer (2026-12-21) | Architecture et démarrage par certificat DÉCIDÉ ; interface et distribution (phase zéro PowerShell et WPF ; v0.0.1 en .msi et .zip signés par la CI GitHub ; v1 MSI complet) DÉCIDÉ ; signature de l'archive et réalisation PROPOSÉ ; authentification cible OUVERT ; révision du 2026-12-23 (nom « CloisonOS VPN », interface refondue, profils importés ou supprimés par l'interface, DNS partagé par NRPT appliqué par le service, zone `cloison.internal`, cible 20 à 100 Mbit/s) DÉCIDÉ ; méthode cible et anti-Evil Twin DÉCIDÉ (2026-12-27) |
| [0034](ADR-0034-automatic-tunnel-firewall-rules.md) | Règles de pare-feu automatiques par tunnel, côté Enclave sur le trafic chiffré ; alias des sources gérés par le tunnel, en lecture seule ; section « Automatiques » (2026-12-23) | Principes, transports (UDP : ESP, 500, 4500 ; TCP 4500 par défaut, option Port Forward), mode ANY limité, sonde, plafond de débit nomade (tâche future, défaut 20/10 Mbit/s) DÉCIDÉ ; mécanismes pf et réglages du plafond PROPOSÉ ; révision du 2026-12-24 : double notation identifiant et UUID, ancres `cloison/enclaves/<id>/tunnels/<id>`, limite des ancres, DNS DÉCIDÉ |
| [0035](ADR-0035-geoip-ip-reputation.md) | GéoIP et réputation des adresses IP : alias natifs, éditables par l'utilisateur (sources propres, corrections), filtre de source des tunnels en mode ANY, règles toujours en lecture seule (2026-12-24) | Principes, puis (révision du 2026-12-24, A29) objets, paquets signés, garde-fous (trois deltas, 20 %), sources communautaires DÉCIDÉ ; sources directes et alias d'exceptions REJETÉ ; paquets devel PROPOSÉ ; filtre derrière le port 443 OUVERT |
| [0036](ADR-0036-package-repositories.md) | Dépôts CloisonOS : accès par certificat mTLS après inscription par CSR (interface, CLI, API ou site pour l'air gap), niveaux gratuit (mise à jour d'une appliance) et souscrit (synchronisation de dépôt, miroirs Pulp ou Foreman), correctifs de sécurité jamais bloqués, statistiques anonymes, exposition par CloisonOS devant des buckets Scaleway privés (2026-12-24) | Principes, inscription, niveaux DÉCIDÉ ; sel et preuve de travail REJETÉ ; révision du 2026-12-24 (A30) : autorité, P-384, quotas de départ, inscription 1 par jour et 3 par an par adresse, frontal intégré au service de l'appliance, conservation DÉCIDÉ ; compteur annuel OUVERT |
| [0037](ADR-0037-interface-address-classes.md) | Filtrage d'interface par classes d'adresses (RFC 6890) : premier niveau de filtrage, groupes de RFC activables, macro-groupes Private, Public, Bogon, Extended considered public, Extended considered private (2026-12-24) | Principes et macro-groupes DÉCIDÉ ; composition, défauts, mécanismes PROPOSÉ |
| [0038](ADR-0038-api-reference-contract-first.md) | L'API, référentiel parent de toutes les intégrations : le contrat d'abord, référentiel des routes (2026-12-26) | DÉCIDÉ (révision A32 arbitrée le 2026-12-26 ; 2026-12-27 : déclaration, impact web et CLI, prise en charge Terraform et Ansible, jeu d'attaques pour chaque route ; bannissements croissants à prévoir) |
| [0039](ADR-0039-web-interface.md) | Interface web : mise en page hybride (navigation latérale, cartes de détail), mobile, densité réglable, vues, confirmations, export JSON (2026-12-27) | DÉCIDÉ (A34 ; session par cookie A33, 2026-12-27) ; pile propre sans framework, état de santé, densité, exposition (A38, 2026-12-27) DÉCIDÉ ; route d'état et cache DÉCIDÉ |
| [0040](ADR-0040-metrics-alloy.md) | Métriques de l'appliance par l'agent Alloy, l'API en mandataire (2026-12-27) | Principe DÉCIDÉ ; mise en œuvre PROPOSÉ (A35) |
| [0041](ADR-0041-strict-json-validation.md) | Validation stricte du JSON reçu par l'API : I-JSON, clés en double et champs inconnus refusés, types stricts, re-sérialisation, plafond de 2 Mio (2026-12-27) | DÉCIDÉ (A40, 2026-12-27), base64url, RFC 3339 et ISO 8601 compris |

## Remplacements à connaître
- « Le tunnel sort de `default` au premier binding » → **REMPLACÉ** par « les tunnels ne quittent jamais `default` » (ADR-0006).
- Mode `strict` → **REJETÉ** au profit de `dedicated` (ADR-0006).
- `ipsec_binding` comme attribut du Perimeter → remplacé par le mode porté par le **binding** (ADR-0006).
- « Meilleure suite acceptée par le pair, écart documenté » → **REMPLACÉ** par « pas de dégradation » (ADR-0009).
- « Développement / production » → **Flex / Locked** (ADR-0010).
- « SSH activable par le client » (ADR-0027) → **REMPLACÉ** par « aucun SSH, ni livré ni activable » (ADR-0029).
- `aegixctl` → **`aegix`** (ADR-0022), puis `aegix` → **`cloison`** (ADR-0022, révision du 2026-12-12).
- Enclave `enclave0`/`root` → **`system`** (ID 0), plus `mgmt` (ID 1) et `edge` (ID 2) non supprimables (ADR-0025, 2026-12-12).
- **AegiX OS** → **CloisonOS** (ADR-0023, 2026-12-12) ; `aegix-init`, `aegix-secretd`, namespace `aegix:` → `cloison-init`, `cloison-secretd`, `cloison:`.
