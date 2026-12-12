# Journal de la session de conception — 2026-12-11 (heures UTC)

Ordre chronologique des échanges de conception. **Q** = question/position du porteur (GuismoJames), **R** = réponse ou proposition de conception, **→** = statut résultant. Ce journal fait foi pour l'ordre des remplacements.

| Heure | Sujet | Échange | → |
|---|---|---|---|
| 18:56 | Nom « FWA » | Q : un firewall « FWA » existe-t-il ? Idée « Firewall A, no need for a plan B ». R : pas de produit exact, mais DynFi FWA-3040, F1 FWA, Fixed Wireless Access, FWaaS. | FWA risqué |
| 19:01 | Branding | Q : FW.A/F.W.A posent problème ; quel branding ? R : critères (unicité, dépôt 9/42, prononciation, filiation, récit, déclinaison) ; pistes AlphaWall, Alfort, Primwall, PrimeGate, Ankora, Rempart, Bastide, Aegix, Arxen. | — |
| 19:04 | Ankora | Q : Ankora OS existe (Linux Debian/Devuan). | REJETÉ |
| 19:08 | Rempart, choix | Q : Rempart Detect, RempartOps ; choix « AegiX OS ». R : vérifier « Aegix » (cybersectools.com), INPI/EUIPO, domaines. | DÉCIDÉ AegiX OS |
| 19:10 | NixOS ? | Q : base NixOS pour le « déployé as-code » ? R : analyse avantages/pertes ; voie médiane FreeBSD + image immuable as-code. | — |
| 19:12 | Base | Q : on reste sur FreeBSD. | DÉCIDÉ |
| 19:25 | Infra, BP-028, ZFS, stack, VPN | Q : 2 FreeBSD Scaleway 2 AZ + Flexible IP ; BP-028 niveau E ; audit natif ; ZFS ou UFS ; BIRD2 + strongSwan ; pas de VPN SSL ; IKEv2/TCP avec TOTP + clés physiques ; WireGuard sans MFA. R : FIP zonale ; ZFS recommandé ; Lynis + contrôles maison ; RFC 4739 cert PIV + EAP-RADIUS privacyIDEA ; risque RFC 8229 clients. | HYPOTHÈSE infra ; DÉCIDÉ BP-028 E, pas de VPN SSL ; PROPOSÉ ZFS, audit, chaîne VPN |
| 19:32 | VRF / vDom | Q : équivalent vDom sur FreeBSD ? nommage ? R : FIB (VRF-lite) vs VNET jails (vDom) ; recommandation VNET jails nommées « Enclave » (enclave0/root, ops, tenant-*, svc-*). | — |
| 19:40 | Enclave, portée | Q : valide VNET jails et « Enclave » ; FIB dans l'Enclave pour des routes à portée ; zone plus large que FortiGate (CIDR, BINAT, routes, règles), « area » ou « space » ? R : concept + mécanismes FIB/pf rtable/BIRD pipe/setfib ; 5 cas d'usage ; nom « Perimeter » (Area = OSPF, Space vague) ; pool FIB. | DÉCIDÉ Enclave ; Perimeter |
| 19:48 | TS 0/0 vs Phase 2 | Q : « Tout cela me paraît bien. » Plusieurs populations dans un même tunnel : Perimeter → Phase 2, ou TS 0/0 + couche après IKE ? R : mode 1 (0/0 + pf) / mode 2 (CHILD_SA par Perimeter, if_ipsec) ; `ipsec_binding: shared | dedicated`. | — |
| 19:54 | Nommage mode | Q : mode 1 « passthrough » ou « transparent » ? Mode demandé au rattachement. R : termes déjà pris ; `shared` / `dedicated` (ou `filtered`/`negotiated`). | DÉCIDÉ mode au rattachement ; REJETÉ passthrough/transparent |
| 19:55 | « strict » | Q : « strict » plutôt que dedicated ? R : accepté avec réserve. | (temporaire) |
| 19:59 | Retour à dedicated | Q : « strict » sous-entend que shared ne l'est pas → `shared` (SA partagée, routage par tag) / `dedicated` (SA dédiée, séparation cryptographique). | DÉCIDÉ ; strict REJETÉ |
| 20:06 | Perimeter obligatoire, cas OPNsense | Q : Perimeter non optionnel ? matérialiser 2 Phase 2 (sans BINAT / avec BINAT). R : obligatoire avec `default` auto ; modèle par intention `remote_prefixes`/`exposures`/`policies`, exemple YAML, 2 CHILD_SA en dedicated, 1 SA en shared. | HYPOTHÈSE de travail |
| 20:10 | N:N, default | Q : valide `default` ; plusieurs tunnels par Perimeter et inversement ? default garde-t-il 0/0 ? R : binding N:N ; default = repli exclusif (le tunnel sort de default) ; garde-fous. | DÉCIDÉ default ; PROPOSÉ binding ; repli exclusif ensuite REMPLACÉ |
| 21:03 | Confirmation | Q : tunnels sans précision → default (read-only, non supprimable) ; Perimeter supprimé → retour à default ? R : oui + default deny-all + `on_delete: rebind_default`. | DÉCIDÉ ; PROPOSÉ on_delete |
| 21:04 | BGP/BFD | Q : à quel niveau ? R : Enclave (identité, profils) / Tunnel (session) / Binding (portée des routes) ; BIRD2 tables + pipes ; session en dedicated. | PROPOSÉ |
| 21:13 | Sonde, default permanent | Q : default = seul ICMP echo vers 203.0.113.254/32 ; tunnels ne quittent jamais default ; shared hérite du 0/0 avec tags ; dedicated ajoute une CHILD_SA ; parenté Enclave pour tunnels et BGP/BFD, Perimeter pour identification/autorisation. R : d'accord, meilleur modèle ; vigilance pairs refusant 0/0, TEST-NET-3 par Enclave, priorité de classement. | DÉCIDÉ (remplace 20:10) |
| 21:25 | Azure, AWS, Scaleway | Q : détailler Azure ; regarder Scaleway VPNaaS et AWS. R : une paire de SA → shared seulement ; Azure UsePolicyBasedTrafficSelectors refuse 0/0 ; AWS 0/0, pas de BFD ; Scaleway BGP seul ; sonde à annoncer en BGP ; profil de pair. | Constats |
| 21:30 | Cross-compatibilité | Q : option CSP sur default/Enclave, ou non-support de modes ? R : compatibilité au niveau tunnel (profil), mode validé ; `require_mode: dedicated`. | PROPOSÉ |
| 21:35 | Liste de profils | Q : liste de 11 profils, templates prévalidés. R : traits, suite ANSSI, versionnage + CI, nommage, `generic-ikev2`, `custom` non validé, coquille stromshield. | PROPOSÉ |
| 21:39 | Crypto | Q : ne proposer ni compiler de protocoles problématiques (IKEv1) ; suites ANSSI seulement. R : retrait au build ; pas de dégradation (corrige 21:35) ; Azure policy-based IKEv1 hors périmètre. | DÉCIDÉ |
| 21:41 | Deux releases | Q : release « développement » (durcissement par config) et « production » (marge raisonnable). R : arbre unique, socle crypto commun, CI double, flavor visible, noms Flex/Locked. | DÉCIDÉ ; modalités PROPOSÉ |
| 21:45 | v0, interpréteurs, API | Q : valide Flex/Locked ; niveau maximal, réduction paranoïaque ; se passer de python/perl ? API Caddy/Node.js ou Go ? R : oui sans interpréteurs ; src.conf ; Go (module Caddy), Rust/C helpers ; évaluer HardenedBSD. | DÉCIDÉ Flex/Locked, réduction ; PROPOSÉ Go |
| 21:49 | HardenedBSD | Q : pas de retard sur FreeBSD, délais CVE. R : bus factor, sync perturbée → FreeBSD + poudriere + patchset minimal. | PROPOSÉ |
| 21:50 | cloud-init | Q : support cloud-init étendu ? R : Python → aegix-init en Go, namespace `aegix:`, runcmd refusé en Locked ; nuageinit limité. | — |
| 21:53 | aegix-init, PRA | Q : valide aegix-init ; rebuild à la dernière bonne config ; cloud-init socle, OpenTofu pour les secrets. R : OpenBAO + token wrappé ; état OpenTofu chiffré ; export Git signé. | DÉCIDÉ ; PROPOSÉ chaîne |
| 21:58 | Secrets locaux | Q : light vault vs umask/ACL ? R : aegix-secretd, injection mémoire, OpenBAO source de vérité, cache local scellé, facteurs de déverrouillage. | — |
| 22:05 | Cache scellé, clés | Q : cible OK ; cache local scellé toujours ; clé CBC compilée, 2 slots, rotation par release. R : garder rotation ; AEAD ; KEK par appliance ; pepper ; vTPM / pair Shamir / Transit / dégradé. | DÉCIDÉ cible + cache ; PROPOSÉ clés |
| 22:08 | FortiGate | Q : comment FortiGate protège ses secrets ? R : CVE-2019-6693, private-data-encryption 6.4+, TPM physique, fuite 15k configs 2025. | Référence |
| 22:13 | Standalone, root | Q : KEK accessible root seul ? renommer root, pas de root pour utilisateurs (sauf Flex) ? R : vTPM > KEK uid secretd + MAC + securelevel > unseal opérateur ; ne pas renommer ; Locked sans su/sudo/doas ; question break-glass. | PROPOSÉ |
| 22:22 | Break-glass, backup, console | Q : recours = reconstruction, donc reprise garantie ; backup S3/SFTP/FTPS/git-like ; n configs ; rollback au boot depuis console CSP ; console fermée. R : versions + ZFS + BEs ; S3 Object Lock, Git, SFTP, pas de FTPS ; flux séparés ; TUI ; règles de rollback. | DÉCIDÉ pas de break-glass + exigences ; PROPOSÉ mise en œuvre |
| 22:32 | Authentification | Q : TOTP natif partout ; web SSO + passkey / local + TOTP ; brise-glace cloud-init sans TOTP ; console ; API/CLI ? R : WebAuthn simple (FQDN) ; brise-glace console only ; passkey impossible en console ; OIDC device flow, mTLS, jetons courts ; pas de SSH Locked. | DÉCIDÉ TOTP + structure web ; PROPOSÉ reste |
| 22:55 | CLI | Q : « aegix » sans ctl. R : OK, démons `aegix-*`. | DÉCIDÉ |
| 23:01 | Corpus | Q : produire ce corpus documentaire. | — |
