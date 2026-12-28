# ADR-0030 — Synchronisation de l'heure : ntpd-rs, NTS obligatoire, démon dans `mgmt`

- **Statut** : implémentation, NTS obligatoire et placement **DÉCIDÉ** (2026-12-20, porteur, B6) ; serveurs par défaut et règle de sortie **DÉCIDÉ** (2026-12-21, porteur) ; reste de la mise en œuvre (privilèges, filtrage du lien inter-Enclave) **PROPOSÉ**, complété par la révision du 2026-12-28 (**DÉCIDÉ**, A46)
- **Liens** : [ADR-0029](ADR-0029-admin-access-no-ssh.md) (TOTP console, état NTP affiché), [ADR-0025](ADR-0025-bootstrap-default-enclaves.md) (Enclaves `system`/`mgmt`/`edge`), [ADR-0004](ADR-0004-isolation-enclaves.md) (inter-Enclave par epair filtrés), [ADR-0012](ADR-0012-attack-surface-reduction.md) (surface), [ADR-0009](ADR-0009-crypto-policy.md) (politique cryptographique)

## Contexte
Le TOTP de la console (ADR-0029) exige une heure juste ; les codes de secours ne couvrent que le repli. La question B6 laissait ouverts les modules DNS, DHCP et NTP ; seul NTP est tranché ici. Deux contraintes : `system` n'a pas de réseau (ADR-0025), et une jail ne règle l'horloge de l'hôte qu'avec les paramètres `allow.adjtime` et `allow.settime` (présents dans FreeBSD 15.2, vérifié sur le banc le 2026-12-20).

Implémentations disponibles en paquets pour FreeBSD 15.2 (vérifié le 2026-12-20) :

| | Version | NTS | Langage, dépendances |
|---|---|---|---|
| ntpd-rs | 1.9.0 | oui, par défaut | Rust, binaire sans dépendance |
| chrony | 4.9 | oui | C ; gnutls, nettle, libedit |
| openntpd | 7.9p1 | non | C ; libretls |
| ntpd (base) | 4.2.8p18 | non | C, code volumineux |

## Décision (DÉCIDÉ 2026-12-20)
1. **ntpd-rs** : sûreté mémoire, NTS natif, aucune dépendance. Le `ntpd` de la base (paquet `FreeBSD-ntp`) est **retiré de l'image**.
2. **NTS obligatoire** (RFC 8915) : aucun NTP non authentifié, jamais, y compris vers un serveur interne ou celui du fournisseur. Sans source NTS joignable, l'heure n'est pas synchronisée : la console l'affiche et le TOTP se replie sur les codes de secours (ADR-0029).
3. **Placement** : le démon tourne dans l'Enclave **`mgmt`**. Il peut joindre :
   - une source NTS **interne**, par l'interface d'administration ;
   - et/ou une source NTS **sur Internet**, par un **lien inter-Enclave** (epair filtré, ADR-0004) de `mgmt` vers `edge`, qui porte la sortie Internet.
4. **Serveurs NTS par défaut** (DÉCIDÉ 2026-12-21) : les six serveurs de RDEM Systems, AS206014 :

   | Serveur | IPv4 | IPv6 |
   |---|---|---|
   | `ntp1.rdem-systems.com` | 45.13.156.1 | 2a00:6420:ffff:ffff::1 |
   | `ntp2.rdem-systems.com` | 45.13.156.2 | 2a00:6420:ffff:ffff::2 |
   | `ntp3.rdem-systems.com` | 45.13.156.3 | 2a00:6420:ffff:ffff::3 |
   | `ntp4.rdem-systems.com` | 45.13.156.4 | 2a00:6420:ffff:ffff::4 |
   | `ntp5.rdem-systems.com` | 45.13.156.5 | 2a00:6420:ffff:ffff::5 |
   | `ntp6.rdem-systems.com` | 45.13.156.6 | 2a00:6420:ffff:ffff::6 |

   La liste reste remplaçable par configuration, sources internes comprises. Vérifié le 2026-12-21, en IPv4 et en IPv6 : les six répondent en NTS-KE (TLS 1.3, ALPN `ntske/1`, certificat valide, AEAD AES-SIV-CMAC-256) et ne désignent ni autre serveur ni autre port : la synchronisation reste sur le même hôte, en UDP 123.
5. **Règle de sortie par défaut** (DÉCIDÉ 2026-12-21) : le trafic NTS n'est autorisé que vers **45.13.156.0/29** (à l'intérieur du préfixe 45.13.156.0/24 de l'AS206014, RDEM Systems) et, en IPv6, vers le bloc équivalent **2a00:6420:ffff:ffff::/125** (::0 à ::7), en TCP 4460 (NTS-KE) et UDP 123 (NTP). Des serveurs configurés hors de ce bloc exigent d'étendre la règle.

## Mise en œuvre (PROPOSÉ)
- **Lien inter-Enclave `mgmt` → `edge`** : un epair créé par la plateforme, objet explicite et visible dans l'API comme tout lien inter-Enclave. Filtrage des deux côtés :
  - sortant de `mgmt` : seul le démon NTP, seulement NTS-KE (TCP 4460) et NTP (UDP 123), vers 45.13.156.0/29 et 2a00:6420:ffff:ffff::/125 par défaut (décision 5), étendu aux serveurs configurés et à ceux que la négociation NTS-KE désigne ;
  - `edge` traduit l'adresse (NAT) vers Internet et n'ouvre **aucun** flux de `edge` vers `mgmt` ;
  - `mgmt` ne reçoit pas de route par défaut générale : seul le trafic du démon NTP emprunte le lien (routage par règle pf ou FIB dédiée).
- **Privilèges horaires** : `allow.adjtime` et `allow.settime` sont accordés à la jail `mgmt` et à elle seule. Une jail enfant dédiée ne suffit pas à les isoler : une jail enfant ne peut pas avoir plus de droits que sa parente. Le démon NTP doit donc être le seul processus root de `mgmt` ; les autres services (relais HTTPS de l'API, etc.) tournent sans privilège. [À vérifier.]
- **Démarrage** : la validation du certificat TLS de NTS-KE suppose une horloge à peu près juste. Les VM reprennent l'horloge de l'hôte au démarrage (Scaleway, OVHcloud, Proxmox) ; si l'écart rend la validation impossible, l'heure reste non synchronisée et la console le signale.
- **Points à vérifier** :
  - ntpd-rs met à jour l'état de synchronisation du noyau (`ntp_adjtime`, `STA_UNSYNC`), que la console lit pour afficher l'état NTP (ADR-0029) ; sinon, la console lit l'état du démon par son socket d'observation ;
  - conformité de la pile TLS de NTS-KE (rustls, TLS 1.3) et de l'AEAD NTS (AES-SIV-CMAC-256) avec l'ADR-0009 ;
  - mode mono-interface (ADR-0025 § 2) : `edge` sans interface, donc seules les sources internes joignables par `mgmt`.
  - le démon résout les noms des serveurs : résolution de la plateforme en DNS over TLS vers FDN (ADR-0031) ; pour que l'heure ne dépende pas du DNS au démarrage, les serveurs NTS sont inscrits dans `/etc/hosts` (ADR-0031, DÉCIDÉ 2026-12-21).

## Conséquences
- B6 : NTP tranché ; résolution DNS de la plateforme tranchée par l'ADR-0031 ; module DNS pour les usagers et DHCP restent ouverts.
- Première dépendance réseau de `mgmt` vers `edge` : le lien inter-Enclave devient un objet du modèle de configuration (schéma déclaratif, API, audit).
- Le paquet `ntpd-rs` entre dans l'inventaire de la base minimale (ADR-0012).
- Les six sources par défaut relèvent d'un seul opérateur : la concordance de trois sources protège d'un serveur défaillant, pas d'une défaillance de l'opérateur. Ajouter des sources internes ou d'un autre opérateur reste possible par configuration, avec extension de la règle de sortie.

## Révision du 2026-12-28 : démon dans la jail `mgmt` (jalon J2)
DÉCIDÉ (A46, 2026-12-28, porteur), avec la révision du même jour de l'[ADR-0025](ADR-0025-bootstrap-default-enclaves.md).

1. **Sans root** : le démon tourne sous l'utilisateur `ntpd` (uid 123) grâce à `mac_ntpd`, avec `allow.adjtime` et `allow.settime` accordés à `mgmt` seule. Essayé dans une jail VNET, à `securelevel` 1 : synchronisation NTS par le lien et saut initial de 151 s. L'état du noyau (`ntp_adjtime`) se lit depuis l'hôte.
2. **Processus root dans `mgmt`** : la règle « le démon NTP, seul processus root » est remplacée par « aucun service root permanent, sauf `dhclient` quand l'interface est en DHCP ».
3. **Socket de `devd`** : ntpd-rs s'arrête s'il ne peut pas ouvrir `/var/run/devd.seqpacket.pipe` (essayé). Ce socket est exposé à `mgmt` seule. Contrepartie acceptée : `mgmt` voit les événements matériels de l'hôte.
4. **Socket d'observation** : dans un répertoire de l'hôte monté dans `mgmt`, pour que `system` n'ait jamais à suivre un chemin contrôlé par la jail.
5. **Routage** : des routes vers les seules destinations autorisées, sans route générale par le lien ni FIB dédiée.
6. **Une seule interface** : les sources par défaut restent utilisables, par la passerelle de `mgmt`, vers les destinations de la décision 5 seulement. Remplace la restriction aux sources internes.
7. **Script rc** : celui du paquet porte `nojail` ; l'hôte lance donc le démon dans la jail par son propre script.
